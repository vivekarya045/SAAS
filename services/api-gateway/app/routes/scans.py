"""
Scan management routes — create, list, stream, and monitor scans.
Delegates heavy work to the Celery processing layer.
"""

import json
import os
import time
import logging
from datetime import datetime
from uuid import uuid4

from flask import Blueprint, request, jsonify, Response, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request
from bson import ObjectId
import redis as redis_module

from app.models.user import User

logger = logging.getLogger(__name__)
scans_bp = Blueprint("scans", __name__)


def _get_db():
    from flask import current_app
    return current_app.config["MONGO_DB"]


# ────────────────────────────────────
# HexStrike scans
# ────────────────────────────────────

@scans_bp.route("/api/scans/hexstrike", methods=["POST"])
@jwt_required()
def create_hexstrike_scan():
    """Create and queue a new HexStrike AI scan."""
    from app.tasks import hexstrike_scan

    db = _get_db()
    current_user = get_jwt_identity()
    data = request.get_json()

    domain = data.get("domain")
    scan_type = data.get("scan_type", "comprehensive")

    if not domain:
        return jsonify({"error": "Domain is required"}), 400

    scan_id = str(uuid4())
    db.scans.insert_one({
        "_id": scan_id,
        "domain": domain,
        "scan_type": scan_type,
        "async_mode": data.get("async_mode", False),
        "status": "queued",
        "scan_mode": "unified",
        "created_by": current_user,
        "created_at": datetime.utcnow(),
        "scan_engine": "hexstrike-ai",
    })

    task = hexstrike_scan.delay(scan_id, domain)

    return jsonify({
        "success": True,
        "scan_id": scan_id,
        "task_id": task.id,
        "message": "HexStrike comprehensive scan queued successfully",
    }), 201


@scans_bp.route("/api/scans/hexstrike", methods=["GET"])
@jwt_required()
def list_hexstrike_scans():
    """List HexStrike scans for the current user."""
    db = _get_db()
    current_user = get_jwt_identity()
    scan_mode = request.args.get("mode")
    limit = int(request.args.get("limit", 100))

    query = {"created_by": current_user}
    if scan_mode:
        query["scan_mode"] = scan_mode

    scans = list(db.scans.find(query, sort=[("created_at", -1)], limit=limit))

    for scan in scans:
        for field in ("created_at", "started_at", "completed_at"):
            if scan.get(field):
                scan[field] = scan[field].isoformat()

    return jsonify({"scans": scans})


@scans_bp.route("/api/scans/hexstrike/<scan_id>", methods=["GET"])
@jwt_required()
def get_hexstrike_scan(scan_id):
    """Get a single scan's metadata."""
    db = _get_db()
    scan = db.scans.find_one({"_id": scan_id})
    if not scan:
        return jsonify({"error": "Scan not found"}), 404

    for field in ("created_at", "started_at", "completed_at", "risk_analysis_completed_at"):
        if scan.get(field):
            scan[field] = scan[field].isoformat()
    scan["_id"] = str(scan["_id"])
    return jsonify(scan)


@scans_bp.route("/api/scans/hexstrike/<scan_id>/stream", methods=["GET"])
@jwt_required()
def stream_hexstrike_scan(scan_id):
    """Stream real-time logs from a HexStrike scan via SSE."""
    db = _get_db()
    scan = db.scans.find_one({"_id": scan_id})
    if not scan:
        return jsonify({"error": "Scan not found"}), 404

    def generate():
        redis_url = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")
        redis_client = redis_module.Redis.from_url(redis_url, decode_responses=True)
        redis_key = f"scan_logs:{scan_id}"

        stream_started_at = time.time()
        last_sent = time.time()
        last_log_index = 0
        # 0 (default) means no stream timeout; set env HEXSTRIKE_STREAM_MAX_DURATION_SEC to enforce one.
        max_duration = int(os.getenv("HEXSTRIKE_STREAM_MAX_DURATION_SEC", "0") or 0)

        yield ": connected\n\n"

        while True:
            current_scan = db.scans.find_one({"_id": scan_id})
            if not current_scan:
                yield "data: " + json.dumps({"type": "error", "message": "Scan not found"}) + "\n\n"
                break

            status = current_scan.get("status")

            # Flush new logs
            log_count = redis_client.llen(redis_key)
            if log_count > last_log_index:
                new_logs = redis_client.lrange(redis_key, last_log_index, -1)
                for log_line in new_logs:
                    yield "data: " + json.dumps({"type": "log", "message": log_line}) + "\n\n"
                    last_sent = time.time()
                last_log_index = log_count

            if status in ("completed", "failed"):
                final_count = redis_client.llen(redis_key)
                if final_count > last_log_index:
                    for log_line in redis_client.lrange(redis_key, last_log_index, -1):
                        yield "data: " + json.dumps({"type": "log", "message": log_line}) + "\n\n"
                yield "data: " + json.dumps({"type": "done", "message": "Scan complete"}) + "\n\n"
                break

            if time.time() - last_sent > 5:
                yield ": heartbeat\n\n"
                last_sent = time.time()

            if max_duration > 0 and (time.time() - stream_started_at > max_duration):
                yield "data: " + json.dumps({"type": "done", "message": "Stream timeout"}) + "\n\n"
                break

            time.sleep(1)

    return Response(
        generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@scans_bp.route("/api/scans/hexstrike/<scan_id>/results", methods=["GET"])
@jwt_required()
def get_hexstrike_scan_results(scan_id):
    """Get aggregated results of a HexStrike scan."""
    db = _get_db()
    scan = db.scans.find_one({"_id": scan_id})
    if not scan:
        return jsonify({"error": "Scan not found"}), 404

    pipeline = [
        {"$match": {
            "scan_id": scan_id,
            "nxdomain": {"$ne": True},
        }},
        {"$sort": {"subdomain": 1, "level": 1}},
        {"$group": {
            "_id": "$subdomain",
            "subdomain": {"$first": "$subdomain"},
            "httpx_status_code": {"$last": "$httpx_status_code"},
            "httpx_title": {"$last": "$httpx_title"},
            "httpx_webserver": {"$last": "$httpx_webserver"},
            "httpx_tech": {"$last": "$httpx_tech"},
            "httpx_a": {"$last": "$httpx_a"},
            "httpx_url": {"$last": "$httpx_url"},
            "httpx_content_length": {"$last": "$httpx_content_length"},
            "httpx_tls_probe_status": {"$last": "$httpx_tls_probe_status"},
            "httpx_tls_subject_cn": {"$last": "$httpx_tls_subject_cn"},
            "httpx_tls_issuer_cn": {"$last": "$httpx_tls_issuer_cn"},
            "httpx_tls_not_before": {"$last": "$httpx_tls_not_before"},
            "httpx_tls_not_after": {"$last": "$httpx_tls_not_after"},
            "httpx_tls_version": {"$last": "$httpx_tls_version"},
            "httpx_tls_cipher": {"$last": "$httpx_tls_cipher"},
            "httpx_tls_fingerprint_hash": {"$last": "$httpx_tls_fingerprint_hash"},
            "httpx_tls_subject_an": {"$last": "$httpx_tls_subject_an"},
            "httpx_tls_issuer_org": {"$last": "$httpx_tls_issuer_org"},
            "httpx_tls_dns_names": {"$last": "$httpx_tls_dns_names"},
            "ssl_certificate": {"$last": "$ssl_certificate"},
            "httpx_cname": {"$last": "$httpx_cname"},
            "dnsx_a": {"$last": "$dnsx_a"},
            "dnsx_host": {"$last": "$dnsx_host"},
            "dnsx_status_code": {"$last": "$dnsx_status_code"},
            "dnsx_ttl": {"$last": "$dnsx_ttl"},
            "dnsx_resolver": {"$last": "$dnsx_resolver"},
            "location": {"$last": "$location"},
            "ports": {"$last": "$ports"},
            "open_ports": {"$last": "$open_ports"},
            "cves": {"$last": "$cves"},
            "total_cves": {"$last": "$total_cves"},
            "total_real_vulnerabilities": {"$last": "$total_real_vulnerabilities"},
            "findings": {"$last": "$findings"},
            "nuclei_matches": {"$last": "$nuclei_matches"},
            "ip": {"$last": "$ip"},
            "status_code": {"$last": "$status_code"},
            "title": {"$last": "$title"},
            "webserver": {"$last": "$webserver"},
            "technologies": {"$last": "$technologies"},
            "nmap": {"$last": "$nmap"},
            "whatweb": {"$last": "$whatweb"},
            "ffuf": {"$last": "$ffuf"},
            "ttl": {"$last": "$ttl"},
            "os_guess": {"$last": "$os_guess"},
            "risk_analysis": {"$last": "$risk_analysis"},
            "risk_score": {"$last": "$risk_score"},
            "risk_summary": {"$last": "$risk_summary"},
            "identified_risks": {"$last": "$identified_risks"},
            "recommended_fixes": {"$last": "$recommended_fixes"},
            "tool_outputs": {"$last": "$tool_outputs"},
            "waf": {"$last": "$waf"},
            "response_headers": {"$last": "$response_headers"},
            "dirsearch": {"$last": "$dirsearch"},
            "gobuster": {"$last": "$gobuster"},
            "dnsx_raw_resp": {"$last": "$dnsx_raw_resp"},
            "dnsx_all": {"$last": "$dnsx_all"},
            "dnsx_timestamp": {"$last": "$dnsx_timestamp"},
            "httpx_tls_wildcard_certificate": {"$last": "$httpx_tls_wildcard_certificate"},
            "cdn": {"$last": "$cdn"},
            "ffuf_results": {"$last": "$ffuf_results"},
            "sqlmap": {"$last": "$sqlmap"},
            "wpscan": {"$last": "$wpscan"},
            "gau": {"$last": "$gau"},
            "waybackurls": {"$last": "$waybackurls"},
            "all_commands": {"$push": "$commands"},
            "all_vulnerabilities": {"$push": "$vulnerabilities"},
            "levels_scanned": {"$push": "$level"},
            "max_level": {"$max": "$level"},
            "scan_mode": {"$last": "$scan_mode"},
            "timestamp": {"$last": "$timestamp"},
            "status": {"$last": "$status"},
        }},
        {"$project": {
            "_id": 0,
            "subdomain": 1,
            "httpx_status_code": 1, "httpx_title": 1, "httpx_webserver": 1, "httpx_tech": 1, "httpx_a": 1,
            "httpx_url": 1, "httpx_content_length": 1,
            "httpx_tls_probe_status": 1, "httpx_tls_subject_cn": 1, "httpx_tls_issuer_cn": 1,
            "httpx_tls_not_before": 1, "httpx_tls_not_after": 1, "httpx_tls_version": 1,
            "httpx_tls_cipher": 1, "httpx_tls_fingerprint_hash": 1,
            "httpx_tls_subject_an": 1, "httpx_tls_issuer_org": 1, "httpx_tls_dns_names": 1,
            "ssl_certificate": 1, "httpx_cname": 1,
            "dnsx_a": 1, "dnsx_host": 1, "dnsx_status_code": 1, "dnsx_ttl": 1, "dnsx_resolver": 1,
            "location": 1, "ports": 1, "open_ports": 1, "cves": 1, "total_cves": 1,
            "total_real_vulnerabilities": 1, "findings": 1,
            "nuclei_matches": 1, "ip": 1, "status_code": 1, "title": 1, "webserver": 1,
            "technologies": 1, "nmap": 1, "whatweb": 1, "ffuf": 1, "ttl": 1, "os_guess": 1,
            "scan_mode": 1, "levels_scanned": 1, "max_level": 1,
            "timestamp": 1, "status": 1,
            "risk_analysis": 1, "risk_score": 1, "risk_summary": 1,
            "identified_risks": 1, "recommended_fixes": 1, "tool_outputs": 1,
            "waf": 1, "response_headers": 1, "dirsearch": 1, "gobuster": 1,
            "dnsx_raw_resp": 1, "dnsx_all": 1, "dnsx_timestamp": 1,
            "httpx_tls_wildcard_certificate": 1, "cdn": 1, "ffuf_results": 1,
            "sqlmap": 1, "wpscan": 1, "gau": 1, "waybackurls": 1,
            "commands": {"$reduce": {"input": "$all_commands", "initialValue": [], "in": {"$concatArrays": ["$$value", "$$this"]}}},
            "vulnerabilities": {"$reduce": {"input": "$all_vulnerabilities", "initialValue": [], "in": {"$concatArrays": ["$$value", "$$this"]}}},
        }},
    ]

    subdomain_results = list(db.subdomain_results.aggregate(pipeline))

    for r in subdomain_results:
        if r.get("timestamp"):
            r["timestamp"] = r["timestamp"].isoformat()

    for field in ("created_at", "started_at", "completed_at"):
        if scan.get(field):
            scan[field] = scan[field].isoformat()

    # Compute totals
    total_vulns = sum(len(r.get("vulnerabilities", [])) for r in subdomain_results)
    total_ports = len({p for r in subdomain_results for p in (r.get("open_ports") or []) if isinstance(p, int)})
    total_cves = len({c for r in subdomain_results for c in (r.get("cves") or []) if c})

    scan["total_subdomains"] = len(subdomain_results)
    scan["total_vulnerabilities"] = total_vulns
    scan["total_ports"] = total_ports
    scan["total_cves"] = total_cves

    return jsonify({
        "scan": scan,
        "results": subdomain_results,
        "total_subdomains": len(subdomain_results),
        "format": "aggregated",
        "scan_mode": scan.get("scan_mode", "unknown"),
    })


# ────────────────────────────────────
# Levelwise scans
# ────────────────────────────────────

@scans_bp.route("/api/scans/levelwise", methods=["POST"])
@jwt_required()
def create_levelwise_scan():
    """Create a levelwise parallel scan."""
    from app.tasks import levelwise_parallel_scan

    db = _get_db()
    current_user = get_jwt_identity()
    data = request.get_json()
    domain = data.get("domain")

    if not domain:
        return jsonify({"error": "Domain is required"}), 400

    scan_id = str(ObjectId())
    db.scans.insert_one({
        "_id": scan_id,
        "domain": domain,
        "scan_method": "levelwise_parallel",
        "status": "queued",
        "created_by": current_user,
        "created_at": datetime.utcnow(),
        "levels_total": 3,
        "levels_completed": 0,
    })

    task = levelwise_parallel_scan.delay(scan_id, domain)

    return jsonify({
        "success": True,
        "scan_id": scan_id,
        "task_id": task.id,
        "domain": domain,
        "scan_method": "levelwise_parallel",
        "message": f"Levelwise parallel scan started for {domain}",
    }), 201


@scans_bp.route("/api/scans/levelwise/<scan_id>", methods=["GET"])
@jwt_required()
def get_levelwise_scan(scan_id):
    """Get levelwise scan status and progress."""
    db = _get_db()
    current_user = get_jwt_identity()

    scan = db.scans.find_one({"_id": scan_id, "created_by": current_user})
    if not scan:
        return jsonify({"error": "Scan not found"}), 404

    total_subdomains = db.subdomain_results.count_documents({"scan_id": scan_id})
    levels_completed = scan.get("levels_completed", 0)
    levels_total = scan.get("levels_total", 3)
    progress = 100 if scan.get("status") == "completed" else (levels_completed / levels_total * 100) if levels_total else 0

    execution_time = 0
    if scan.get("started_at"):
        end = scan.get("completed_at", datetime.utcnow())
        execution_time = (end - scan["started_at"]).total_seconds()

    return jsonify({
        "scan": {
            "_id": scan["_id"],
            "domain": scan.get("domain"),
            "status": scan.get("status"),
            "execution_time": scan.get("execution_time", execution_time),
            "summary": scan.get("summary", {}),
        },
        "progress": {
            "percentage": progress,
            "levels_completed": levels_completed,
            "levels_total": levels_total,
            "subdomains_processed": total_subdomains,
            "status": scan.get("status"),
        },
    })


# ────────────────────────────────────
# Ultra-fast scans
# ────────────────────────────────────

@scans_bp.route("/api/scans/ultra-fast", methods=["POST"])
@jwt_required()
def create_ultra_fast_scan():
    """Create an ultra-fast parallel scan."""
    from app.tasks import hexstrike_scan

    db = _get_db()
    current_user = get_jwt_identity()
    data = request.get_json()

    domain = data.get("domain")
    scan_mode = data.get("mode", "ultra")

    if not domain:
        return jsonify({"error": "Domain is required"}), 400
    if scan_mode not in ("ultra", "async"):
        return jsonify({"error": "Mode must be 'ultra' or 'async'"}), 400

    scan_id = str(uuid4())
    db.scans.insert_one({
        "_id": scan_id,
        "domain": domain,
        "scan_type": "ultra-fast-parallel",
        "mode": scan_mode,
        "status": "queued",
        "created_by": current_user,
        "created_at": datetime.utcnow(),
        "scan_engine": "ultra-fast-parallel" if scan_mode == "ultra" else "async-ultra-fast",
    })

    task = hexstrike_scan.delay(scan_id, domain)

    return jsonify({
        "success": True,
        "scan_id": scan_id,
        "task_id": task.id,
        "domain": domain,
        "status": "queued",
        "message": "HexStrike scan queued",
    }), 201


@scans_bp.route("/api/scans/ultra-fast", methods=["GET"])
@jwt_required()
def list_ultra_fast_scans():
    """List ultra-fast scans for the current user."""
    db = _get_db()
    current_user = get_jwt_identity()

    scans = list(db.scans.find(
        {"created_by": current_user, "scan_type": "ultra-fast-parallel"},
        sort=[("created_at", -1)],
    ))

    for scan in scans:
        for field in ("created_at", "started_at", "completed_at"):
            if scan.get(field):
                scan[field] = scan[field].isoformat()

    return jsonify({"scans": scans})


@scans_bp.route("/api/scans/ultra-fast/<scan_id>", methods=["GET"])
@jwt_required()
def get_ultra_fast_scan(scan_id):
    """Get ultra-fast scan status."""
    db = _get_db()
    current_user = get_jwt_identity()

    scan = db.scans.find_one({"_id": scan_id, "created_by": current_user})
    if not scan:
        return jsonify({"error": "Scan not found"}), 404

    for field in ("created_at", "started_at", "completed_at"):
        if scan.get(field):
            scan[field] = scan[field].isoformat()

    return jsonify({"scan": scan})


@scans_bp.route("/api/scans/ultra-fast/<scan_id>/results", methods=["GET"])
@jwt_required()
def get_ultra_fast_scan_results(scan_id):
    """Get paginated ultra-fast scan results."""
    db = _get_db()
    current_user = get_jwt_identity()

    scan = db.scans.find_one({"_id": scan_id, "created_by": current_user})
    if not scan:
        return jsonify({"error": "Scan not found"}), 404

    page = int(request.args.get("page", 1))
    limit = min(int(request.args.get("limit", 50)), 200)
    skip = (page - 1) * limit

    query = {"scan_id": scan_id}
    severity = request.args.get("severity")
    if severity:
        query["vulnerabilities.severity"] = severity

    results = list(db.subdomain_results.find(query).skip(skip).limit(limit))
    total_count = db.subdomain_results.count_documents(query)

    for r in results:
        if r.get("_id"):
            r["_id"] = str(r["_id"])
        if r.get("timestamp"):
            r["timestamp"] = r["timestamp"].isoformat()

    return jsonify({
        "results": results,
        "pagination": {"page": page, "limit": limit, "total": total_count, "pages": (total_count + limit - 1) // limit},
    })


# ────────────────────────────────────
# SSE streaming endpoints (rescan)
# ────────────────────────────────────

@scans_bp.route("/rescan/stream")
def rescan_stream():
    """Stream a HexStrike AI scan for a domain via SSE."""
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    domain = request.args.get("domain", "").strip().replace(",", ".").replace(" ", "")
    if not domain:
        return jsonify({"error": "Missing domain parameter"}), 400
    if not all(c.isalnum() or c in ".-" for c in domain):
        return jsonify({"error": f"Invalid domain format: {domain}"}), 400

    db = _get_db()

    def generate():
        from app.tasks import hexstrike_scan as _hexstrike_scan
        from app.hexstrike_manager import HexStrikeManager

        scan_id = str(uuid4())
        db.scans.insert_one({
            "_id": scan_id,
            "domain": domain,
            "scan_type": "comprehensive",
            "status": "running",
            "created_by": user_id,
            "created_at": datetime.utcnow(),
            "scan_engine": "hexstrike-ai-stream",
        })

        yield ": connected\n\n"
        try:
            hexstrike_manager = HexStrikeManager(
                hexstrike_url=os.getenv("HEXSTRIKE_URL", "http://scanning-engine:8888")
            )
            results = hexstrike_manager.scan_all_subdomains_parallel(domain)

            if not results:
                raise Exception("HexStrike scan returned no results")

            for idx, result in enumerate(results, 1):
                if result.get("subdomain"):
                    result.update({"scan_id": scan_id, "domain": domain, "scanned_at": datetime.utcnow()})
                    db.subdomain_results.insert_one(result)
                    yield f"data: {json.dumps({'type': 'result', 'count': idx, 'subdomain': result.get('subdomain')})}\n\n"

            db.scans.update_one(
                {"_id": scan_id},
                {"$set": {"status": "completed", "completed_at": datetime.utcnow(), "total_subdomains": len(results)}},
            )
            yield f'data: {{"type":"done","message":"HexStrike AI scan complete","count":{len(results)}}}\n\n'

        except Exception as e:
            logger.error(f"HexStrike stream scan failed: {e}")
            db.scans.update_one({"_id": scan_id}, {"$set": {"status": "failed", "error": str(e)}})
            yield f'data: {{"type":"error","message":"{str(e)}"}}\n\n'

    return Response(generate(), mimetype="text/event-stream")


@scans_bp.route("/rescan/stream_subfinder_dnsx_httpx")
def rescan_stream_subfinder():
    """Stream subfinder scan via SSE with Redis log streaming."""
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    domain = request.args.get("domain", "").strip().replace(",", ".").replace(" ", "")
    if not domain:
        return jsonify({"error": "Missing domain parameter"}), 400

    db = _get_db()

    def generate():
        from app.tasks import hexstrike_scan as _hexstrike_scan

        yield ": connected\n\n"
        last_sent = time.time()

        try:
            scan_id = str(uuid4())
            db.scans.insert_one({
                "_id": scan_id,
                "domain": domain,
                "scan_type": "levelwise_parallel",
                "scan_mode": "subfinder",
                "status": "running",
                "created_by": user_id,
                "created_at": datetime.utcnow(),
                "engine": "hexstrike-levelwise",
            })

            task = _hexstrike_scan.delay(scan_id, domain)

            redis_url = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")
            redis_client = redis_module.Redis.from_url(redis_url, decode_responses=True)
            redis_key = f"scan_logs:{scan_id}"
            last_log_index = 0

            while True:
                logs = redis_client.lrange(redis_key, last_log_index, -1)
                for log in logs:
                    if log and log.strip():
                        yield f'data: {{"type":"log","message":"{log}","level":"info"}}\n\n'
                        last_log_index += 1
                        last_sent = time.time()

                scan = db.scans.find_one({"_id": scan_id})
                if not scan:
                    yield f'data: {{"type":"error","message":"Scan not found"}}\n\n'
                    break

                status = scan.get("status")
                if status == "completed":
                    final_logs = redis_client.lrange(redis_key, last_log_index, -1)
                    for log in final_logs:
                        if log and log.strip():
                            yield f'data: {{"type":"log","message":"{log}","level":"info"}}\n\n'

                    results = list(db.subdomain_results.find({"scan_id": scan_id}))
                    for result in results:
                        result["_id"] = str(result.get("_id", ""))
                        for key, value in result.items():
                            if isinstance(value, datetime):
                                result[key] = value.isoformat()
                        yield f"data: {json.dumps(result)}\n\n"

                    yield f'data: {{"type":"done","message":"Scan complete!","scan_id":"{scan_id}"}}\n\n'
                    break
                elif status == "failed":
                    error_msg = scan.get("error", "Unknown error")
                    yield f'data: {{"type":"error","message":"Scan failed: {error_msg}"}}\n\n'
                    break

                if time.time() - last_sent > 15:
                    yield ": keep-alive\n\n"
                    last_sent = time.time()

                time.sleep(1)

        except Exception as e:
            yield f'data: {{"type":"error","message":"Could not start pipeline: {str(e)}"}}\n\n'

    return Response(generate(), mimetype="text/event-stream")


@scans_bp.route("/scan/comprehensive")
def scan_comprehensive():
    """Comprehensive scan with levelwise parallel execution via SSE."""
    verify_jwt_in_request()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    domain = request.args.get("domain", "").strip().replace(",", ".").replace(" ", "")
    if not domain:
        return jsonify({"error": "Missing domain parameter"}), 400

    db = _get_db()

    def generate():
        from app.tasks import levelwise_parallel_scan

        yield ": connected\n\n"
        last_sent = time.time()

        try:
            scan_id = str(uuid4())
            db.scans.insert_one({
                "_id": scan_id,
                "domain": domain,
                "scan_type": "levelwise_parallel",
                "scan_mode": "unified",
                "status": "running",
                "created_by": user_id,
                "created_at": datetime.utcnow(),
                "engine": "hexstrike-levelwise",
            })

            task = levelwise_parallel_scan.delay(scan_id, domain)

            while True:
                scan = db.scans.find_one({"_id": scan_id})
                if not scan:
                    yield f'data: {{"type":"error","message":"Scan not found"}}\n\n'
                    break

                status = scan.get("status")
                if status == "completed":
                    summary = scan.get("summary", {})
                    exec_mins = scan.get("execution_time", 0) / 60
                    yield f'data: {{"type":"done","message":"Pipeline complete","scan_id":"{scan_id}"}}\n\n'
                    break
                elif status == "failed":
                    error = scan.get("error", "Unknown error")
                    yield f'data: {{"type":"error","message":"Scan failed: {error}"}}\n\n'
                    break
                else:
                    completed = db.subdomain_results.count_documents({"scan_id": scan_id})
                    total = scan.get("total_subdomains", 0)
                    if total > 0 and time.time() - last_sent > 3:
                        pct = (completed / total) * 100
                        yield f'data: {{"type":"log","message":"Progress: {completed}/{total} ({pct:.0f}%)","level":"info"}}\n\n'
                        last_sent = time.time()

                time.sleep(2)
                if time.time() - last_sent > 10:
                    yield ": keep-alive\n\n"
                    last_sent = time.time()

        except Exception as e:
            yield f'data: {{"type":"error","message":"Failed to start: {str(e)}"}}\n\n'

    return Response(generate(), mimetype="text/event-stream")


# ────────────────────────────────────
# HexStrike health / analyze
# ────────────────────────────────────

@scans_bp.route("/api/hexstrike/health", methods=["GET"])
@jwt_required()
def hexstrike_health():
    """Check HexStrike server health."""
    import requests as http_requests

    hexstrike_url = os.getenv("HEXSTRIKE_URL", "http://scanning-engine:8888")
    try:
        resp = http_requests.get(f"{hexstrike_url}/health", timeout=5)
        return jsonify({"status": "online" if resp.status_code == 200 else "offline", "server": hexstrike_url})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


# hexstrike_analyze — DISABLED: intelligence service not in use.
# @scans_bp.route("/api/hexstrike/analyze", methods=["POST"])
# @jwt_required()
# def hexstrike_analyze():
#     """Proxy AI-powered target analysis to HexStrike server."""
#     import requests as http_requests
#
#     data = request.get_json()
#     target = data.get("target")
#     if not target:
#         return jsonify({"error": "Target domain is required"}), 400
#
#     hexstrike_url = os.getenv("HEXSTRIKE_URL", "http://hexstrike-server:8888")
#     try:
#         resp = http_requests.post(f"{hexstrike_url}/api/intelligence/analyze", json={"target": target}, timeout=30)
#         if resp.status_code == 200:
#             return jsonify(resp.json())
#         return jsonify({"error": "HexStrike analysis failed"}), 500
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# ────────────────────────────────────
# Background / trigger
# ────────────────────────────────────

@scans_bp.route("/api/trigger_background_scan", methods=["POST"])
@jwt_required()
def trigger_background_scan():
    """Trigger a background scan via Celery."""
    from app.tasks import hexstrike_scan

    db = _get_db()
    data = request.get_json() or {}
    domain = data.get("domain")

    scan_id = str(uuid4())
    db.scans.insert_one({"_id": scan_id, "domain": domain, "status": "queued", "created_at": datetime.utcnow()})
    task = hexstrike_scan.delay(scan_id, domain)

    return jsonify({"status": "success", "message": f"Background scan queued for {domain}", "task_id": task.id}), 202


@scans_bp.route("/api/background_scan_status/<task_id>", methods=["GET"])
@jwt_required()
def background_scan_status(task_id):
    """Check Celery task status."""
    from celery.result import AsyncResult
    from app.tasks import celery_app

    task = AsyncResult(task_id, app=celery_app)

    state_map = {
        "PENDING": {"status": "pending", "message": "Waiting in queue"},
        "STARTED": {"status": "running", "message": "Currently running"},
        "SUCCESS": {"status": "completed", "result": task.result},
        "FAILURE": {"status": "failed", "error": str(task.info)},
    }
    return jsonify(state_map.get(task.state, {"status": task.state, "message": str(task.info)}))
