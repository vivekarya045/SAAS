"""
Results routes — fetch scan results, ports, ffuf, ZAP alerts.
"""

import os
import requests as http_requests
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from bson.son import SON

from app.models.user import User

results_bp = Blueprint("results", __name__)


def _get_db():
    from flask import current_app
    return current_app.config["MONGO_DB"]


@results_bp.route("/results")
@jwt_required()
def results():
    """Get latest scan results (legacy knockpy collection)."""
    db = _get_db()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    collection = db.scan_results
    scan_id = request.args.get("scan_id")

    if scan_id:
        domains = list(collection.find({"scan_id": scan_id}, {"_id": 0}))
        if not domains:
            return jsonify({"error": "No data found for this scan_id"}), 404
        return jsonify(domains)

    pipeline = [
        {"$match": {"scan_id": {"$exists": True}}},
        {"$sort": {"scanned_at": -1}},
        {"$group": {"_id": "$scan_id", "latest_time": {"$first": "$scanned_at"}}},
        {"$sort": {"latest_time": -1}},
        {"$limit": 1},
    ]
    latest_scan = list(collection.aggregate(pipeline))

    if latest_scan:
        return jsonify(list(collection.find({"scan_id": latest_scan[0]["_id"]}, {"_id": 0})))

    # Legacy fallback
    fallback = [
        {"$sort": {"scanned_at": -1}},
        {"$group": {"_id": {"$ifNull": ["$subdomain", "$domain"]}, "latest": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$latest"}},
        {"$sort": {"domain": 1}},
        {"$project": {"_id": 0}},
    ]
    data = list(collection.aggregate(fallback))
    if not data:
        return jsonify({"error": "No stored results"}), 404
    return jsonify(data)


@results_bp.route("/resultssubfinder")
@jwt_required()
def resultssubfinder():
    """Get latest subfinder scan results."""
    db = _get_db()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    collection = db.scan_results_subfinder

    pipeline = [
        {"$match": {"scan_id": {"$exists": True}}},
        {"$sort": SON([("scanned_at", -1)])},
        {"$group": {"_id": "$scan_id", "latest_time": {"$first": "$scanned_at"}}},
        {"$sort": {"latest_time": -1}},
        {"$limit": 1},
    ]
    latest_scan = list(collection.aggregate(pipeline))
    if not latest_scan:
        return jsonify({"error": "No scan data found"}), 404

    return jsonify(list(collection.find({"scan_id": latest_scan[0]["_id"]}, {"_id": 0})))


@results_bp.route("/resultssubfinderchart")
@jwt_required()
def resultssubfinderchart():
    """Get subfinder scan results for charting (optionally by scan_id)."""
    db = _get_db()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    collection = db.scan_results_subfinder
    scan_id = request.args.get("scan_id")

    if scan_id:
        subs = list(collection.find({"scan_id": scan_id}, {"_id": 0}))
        if not subs:
            return jsonify({"error": "No data found for this scan_id"}), 404
        return jsonify(subs)

    pipeline = [
        {"$match": {"scan_id": {"$exists": True}}},
        {"$sort": SON([("scanned_at", -1)])},
        {"$group": {"_id": "$scan_id", "latest_time": {"$first": "$scanned_at"}}},
        {"$sort": {"latest_time": -1}},
        {"$limit": 1},
    ]
    latest = list(collection.aggregate(pipeline))
    if not latest:
        return jsonify({"error": "No scan data found"}), 404

    return jsonify(list(collection.find({"scan_id": latest[0]["_id"]}, {"_id": 0})))


@results_bp.route("/recent-scan-json")
@jwt_required()
def recent_scan_json():
    """Get complete JSON data of recent HexStrike scans."""
    db = _get_db()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    scan_type = request.args.get("scan_type", "subfinder")
    limit = int(request.args.get("limit", 1))

    recent_scans = list(db.scans.find(
        {"scan_mode": scan_type, "status": "completed", "created_by": user_id},
        sort=[("created_at", -1)],
        limit=limit,
    ))

    if not recent_scans:
        return jsonify({"error": f"No completed {scan_type} scans found"}), 404

    result = []
    for scan in recent_scans:
        sid = scan["_id"]
        subdomain_data = list(db.subdomain_results.find({"scan_id": sid}, {"_id": 0}))
        scan_metadata = {
            "scan_id": sid,
            "domain": scan.get("domain"),
            "scan_type": scan_type,
            "status": scan.get("status"),
            "created_at": scan.get("created_at").isoformat() if scan.get("created_at") else None,
            "started_at": scan.get("started_at").isoformat() if scan.get("started_at") else None,
            "completed_at": scan.get("completed_at").isoformat() if scan.get("completed_at") else None,
            "total_subdomains": len(subdomain_data),
            "config": scan.get("config", {}),
        }
        result.append({"scan_metadata": scan_metadata, "subdomains": subdomain_data})

    return jsonify(result[0] if limit == 1 else result)


# ────────────────────────────────────
# Detail endpoints (ports, ffuf, zap)
# ────────────────────────────────────

@results_bp.route("/api/getPorts", methods=["GET"])
def get_ports():
    """Get open ports for a domain from scan_results."""
    db = _get_db()
    domain = request.args.get("subdomain")
    if not domain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    doc = db.scan_results.find_one({"domain": domain})
    if not doc:
        return jsonify({"error": "No record found for this domain"}), 404

    open_ports = doc.get("nmap", {}).get("open_ports", [])
    if not open_ports:
        open_ports = doc.get("open_ports", [])
    if not open_ports and doc.get("ports"):
        open_ports = [p.get("port") for p in doc.get("ports", []) if isinstance(p, dict) and p.get("port")]
    return jsonify({"open_ports": open_ports}), 200


@results_bp.route("/api/getPorts_subfinder", methods=["GET"])
def get_ports_subfinder():
    """Get open ports for a subdomain (subfinder / hexstrike collections)."""
    db = _get_db()
    domain = request.args.get("subdomain")
    if not domain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    doc = (
        db.scan_results_subfinder.find_one({"subdomain": domain})
        or db.subdomain_results.find_one({"subdomain": domain})
        or db.subdomain_results.find_one({"domain": domain})
    )

    if not doc:
        return jsonify({"error": "No record found for this domain"}), 404

    open_ports = doc.get("nmap", {}).get("open_ports", [])
    if not open_ports:
        open_ports = doc.get("open_ports", [])
    if not open_ports and doc.get("ports"):
        open_ports = [p.get("port") for p in doc.get("ports", []) if isinstance(p, dict) and p.get("port")]
    return jsonify({"open_ports": open_ports}), 200


@results_bp.route("/api/getFfuf_subfinder", methods=["GET"])
def get_ffuf():
    """Get ffuf results for a subdomain."""
    db = _get_db()
    domain = request.args.get("subdomain")
    if not domain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    doc = (
        db.scan_results_subfinder.find_one({"subdomain": domain})
        or db.subdomain_results.find_one({"subdomain": domain})
        or db.subdomain_results.find_one({"domain": domain})
    )

    if not doc:
        return jsonify({"error": "No record found for this domain"}), 404

    # Check multiple storage formats for FFUF data
    ffuf_results = doc.get("ffuf", {}).get("results", [])
    if not ffuf_results:
        ffuf_results = doc.get("ffuf_results", [])

    return jsonify({"ffuf": {"results": ffuf_results}, "ffuf_results": ffuf_results}), 200


@results_bp.route("/api/scan_ffuf", methods=["POST"])
@jwt_required()
def scan_ffuf_on_demand():
    """Trigger on-demand FFUF directory bruteforce via scanning engine."""
    data = request.get_json() or {}
    subdomain = (data.get("subdomain") or "").strip()
    if not subdomain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    hexstrike_url = os.getenv("HEXSTRIKE_URL", "http://scanning-engine:8888")
    try:
        resp = http_requests.post(
            f"{hexstrike_url}/api/scan_ffuf",
            json={"subdomain": subdomain},
            timeout=120,
        )
        result = resp.json()

        # Persist results to MongoDB for later retrieval
        ffuf_results = result.get("ffuf", {}).get("results", [])
        if ffuf_results:
            db = _get_db()
            db.subdomain_results.update_one(
                {"subdomain": subdomain},
                {"$set": {
                    "ffuf": {"results": ffuf_results},
                    "ffuf_results": ffuf_results,
                }},
                upsert=False,
            )
            db.scan_results_subfinder.update_one(
                {"subdomain": subdomain},
                {"$set": {
                    "ffuf": {"results": ffuf_results},
                    "ffuf_results": ffuf_results,
                }},
                upsert=False,
            )

        return jsonify(result), resp.status_code
    except http_requests.Timeout:
        return jsonify({"error": "FFUF scan timed out", "ffuf": {"results": []}}), 504
    except Exception as e:
        return jsonify({"error": str(e), "ffuf": {"results": []}}), 500


@results_bp.route("/api/scan_nuclei", methods=["POST"])
@jwt_required()
def scan_nuclei_on_demand():
    """Trigger on-demand Nuclei CVE scan via scanning engine."""
    data = request.get_json() or {}
    subdomain = (data.get("subdomain") or "").strip()
    if not subdomain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    hexstrike_url = os.getenv("HEXSTRIKE_URL", "http://scanning-engine:8888")
    try:
        resp = http_requests.post(
            f"{hexstrike_url}/api/scan_nuclei",
            json={"subdomain": subdomain},
            timeout=120,
        )
        result = resp.json()

        # Persist results to MongoDB
        vulns = result.get("vulnerabilities", [])
        cves = result.get("cves", [])
        if vulns or cves:
            db = _get_db()
            update_fields = {}
            if vulns:
                update_fields["vulnerabilities"] = vulns
            if cves:
                update_fields["cves"] = cves
                update_fields["total_cves"] = len(cves)
            for collection_name in ("subdomain_results", "scan_results_subfinder"):
                getattr(db, collection_name).update_one(
                    {"subdomain": subdomain},
                    {"$set": update_fields},
                    upsert=False,
                )

        return jsonify(result), resp.status_code
    except http_requests.Timeout:
        return jsonify({"error": "Nuclei scan timed out", "vulnerabilities": [], "cves": []}), 504
    except Exception as e:
        return jsonify({"error": str(e), "vulnerabilities": [], "cves": []}), 500


@results_bp.route("/api/getZapAlerts", methods=["GET"])
def get_zap_alerts():
    """Get ZAP alerts for a domain."""
    db = _get_db()
    domain = request.args.get("subdomain")
    if not domain:
        return jsonify({"error": "Missing 'subdomain' parameter"}), 400

    doc = db.scan_results.find_one({"domain": domain})
    if not doc:
        return jsonify({"error": "No record found for this domain"}), 404

    return jsonify({"alerts": doc.get("zap", {}).get("alerts", [])}), 200
