"""
Statistics and analytics routes — dashboard stats, scan trends, risk analysis.
"""

import logging
from datetime import datetime, timedelta

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from app.models.user import User

logger = logging.getLogger(__name__)
stats_bp = Blueprint("stats", __name__)


def _get_db():
    from flask import current_app
    return current_app.config["MONGO_DB"]


@stats_bp.route("/api/statistics")
@jwt_required()
def get_statistics():
    """Get comprehensive statistics for the HexStrike AI dashboard."""
    try:
        import pytz

        db = _get_db()
        user_id = get_jwt_identity()
        user = User.find_by_id(user_id)
        if not user:
            return jsonify({"error": "Unauthorized"}), 401

        target = db.subdomain_results

        total_scans = len(list(target.distinct("scan_id")))
        total_subdomains = target.count_documents({})

        vuln_pipe = [
            {"$match": {}},
            {"$unwind": {"path": "$vulnerabilities", "preserveNullAndEmptyArrays": False}},
            {"$count": "total"},
        ]
        vuln_result = list(target.aggregate(vuln_pipe))
        total_vulnerabilities = vuln_result[0]["total"] if vuln_result else 0

        utc_tz = pytz.UTC
        ist_tz = pytz.timezone("Asia/Kolkata")

        scans_pipeline = [
            {"$match": {"status": "completed"}},
            {"$sort": {"created_at": -1}},
            {"$limit": 10},
            {"$lookup": {"from": "subdomain_results", "localField": "_id", "foreignField": "scan_id", "as": "results"}},
            {"$project": {"_id": 1, "created_at": 1, "subdomain_count": {"$size": "$results"}}},
        ]
        scans_trend = list(db.scans.aggregate(scans_pipeline))

        scan_trends = []
        for scan in scans_trend:
            try:
                created_at = scan.get("created_at")
                if isinstance(created_at, datetime):
                    if created_at.tzinfo is None:
                        created_at = utc_tz.localize(created_at)
                    scan_trends.append({
                        "date": created_at.astimezone(ist_tz).strftime("%b %d %H:%M"),
                        "scans": scan.get("subdomain_count", 0),
                        "subdomains": scan.get("subdomain_count", 0),
                    })
                elif isinstance(created_at, str):
                    dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = utc_tz.localize(dt)
                    scan_trends.append({
                        "date": dt.astimezone(ist_tz).strftime("%b %d %H:%M"),
                        "scans": scan.get("subdomain_count", 0),
                        "subdomains": scan.get("subdomain_count", 0),
                    })
            except Exception as e:
                logger.warning(f"Error formatting trend data: {e}")

        # Severity distribution
        sev_pipe = [
            {"$match": {}},
            {"$unwind": {"path": "$vulnerabilities", "preserveNullAndEmptyArrays": False}},
            {"$group": {"_id": "$vulnerabilities.severity", "count": {"$sum": 1}}},
        ]
        severity_map = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
        for item in target.aggregate(sev_pipe):
            sev = item.get("_id", "info")
            if sev in severity_map:
                severity_map[sev] = item.get("count", 0)

        # Alerts (high/critical)
        alerts_pipe = [
            {"$match": {"vulnerabilities": {"$exists": True, "$ne": []}}},
            {"$unwind": "$vulnerabilities"},
            {"$match": {"vulnerabilities.severity": {"$in": ["critical", "high"]}}},
            {"$sort": {"scanned_at": -1}},
            {"$limit": 10},
            {"$project": {
                "subdomain": {"$ifNull": ["$subdomain", "$domain"]},
                "severity": "$vulnerabilities.severity",
                "message": "$vulnerabilities.name",
                "details": "$vulnerabilities.description",
                "tool": "$vulnerabilities.tool",
            }},
        ]
        alerts = list(target.aggregate(alerts_pipe))

        return jsonify({
            "stats": {
                "total_scans": total_scans,
                "total_subdomains": total_subdomains,
                "total_vulnerabilities": total_vulnerabilities,
            },
            "scan_trends": scan_trends if scan_trends else [{"date": "No data", "scans": 0}],
            "severity_distribution": severity_map,
            "alerts": alerts,
            "scan_mode": "hexstrike_ai",
        })

    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        return jsonify({
            "error": "Failed to fetch statistics",
            "stats": {"total_scans": 0, "total_subdomains": 0, "total_vulnerabilities": 0},
            "scan_trends": [],
            "severity_distribution": {"critical": 0, "high": 0, "medium": 0, "low": 0},
            "alerts": [],
        }), 500


@stats_bp.route("/scan-trends")
@jwt_required()
def scan_trends():
    """Get scan trend data for charting."""
    db = _get_db()
    user_id = get_jwt_identity()
    user = User.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Unauthorized"}), 401

    scan_type = request.args.get("scan_type", "subfinder")
    target_collection = db.scan_results_subfinder if scan_type == "subfinder" else db.scan_results

    pipeline = [
        {"$match": {"scan_id": {"$exists": True}}},
        {"$group": {
            "_id": "$scan_id",
            "scanned_at_clean": {"$first": "$scanned_at"},
            "subdomains": {"$sum": 1},
            "vulnerabilities": {
                "$sum": {"$cond": [{"$gt": [{"$size": {"$ifNull": ["$vulnerabilities", []]}}, 0]}, 1, 0]}
            },
        }},
        {"$sort": {"scanned_at_clean": 1}},
    ]

    results = list(target_collection.aggregate(pipeline))
    if not results:
        return jsonify({"error": "No scan trends found"}), 404
    return jsonify(results)


# ────────────────────────────────────
# Ollama / Risk Analysis — DISABLED: risk is calculated locally for now.
# Uncomment when Ollama integration is ready for production.
# ────────────────────────────────────

# @stats_bp.route("/api/ollama/status", methods=["GET"])
# @jwt_required()
# def check_ollama_status():
#     """Check Ollama readiness."""
#     try:
#         from utils.ollama_risk_analyzer import check_ollama_connection, ensure_model_pulled
#
#         if not check_ollama_connection():
#             return jsonify({"status": "offline", "message": "Ollama service is not responding"}), 503
#         ensure_model_pulled()
#         return jsonify({"status": "online", "model": "mistral", "message": "Ollama is ready"})
#     except Exception as e:
#         logger.error(f"Error checking Ollama status: {e}")
#         return jsonify({"status": "error", "message": str(e)}), 500


# @stats_bp.route("/api/analyze-risk", methods=["POST"])
# @jwt_required()
# def analyze_subdomain_risk():
#     """Analyze subdomain data for security risks using Ollama."""
#     try:
#         from utils.ollama_risk_analyzer import analyze_subdomain_risk as _analyze, get_risk_color, check_ollama_connection, ensure_model_pulled
#
#         data = request.get_json()
#         subdomain_data = data.get("subdomain_data", {})
#         if not subdomain_data:
#             return jsonify({"error": "No subdomain data provided"}), 400
#
#         if not check_ollama_connection():
#             ensure_model_pulled()
#             return jsonify({
#                 "error": "Ollama service starting",
#                 "status": "loading",
#                 "message": "Ollama is initializing.",
#             }), 202
#
#         analysis = _analyze(subdomain_data)
#         if analysis is None:
#             return jsonify({"error": "Failed to perform analysis", "status": "error"}), 503
#
#         risk_score = analysis.get("risk_score", 0)
#         return jsonify({
#             "success": True,
#             "analysis": analysis,
#             "risk_color": get_risk_color(risk_score),
#             "risk_level": next(
#                 (lbl for threshold, lbl in [(80, "critical"), (60, "high"), (40, "medium"), (20, "low"), (0, "minimal")] if risk_score >= threshold),
#                 "minimal",
#             ),
#         })
#     except Exception as e:
#         logger.error(f"Error in risk analysis: {e}")
#         return jsonify({"error": str(e), "status": "error"}), 500


# @stats_bp.route("/api/trigger-risk-analysis/<scan_id>", methods=["POST"])
# @jwt_required()
# def trigger_risk_analysis_for_scan(scan_id):
#     """Manually trigger batch risk analysis for a completed scan."""
#     try:
#         from bson import ObjectId
#         from app.tasks import analyze_hexstrike_results_risk
#
#         db = _get_db()
#         scan = db.scans.find_one({"_id": ObjectId(scan_id)})
#         if not scan:
#             return jsonify({"error": "Scan not found"}), 404
#         if scan.get("status") != "completed":
#             return jsonify({"error": "Scan not completed yet"}), 400
#
#         task = analyze_hexstrike_results_risk.delay(scan_id)
#         db.scans.update_one(
#             {"_id": ObjectId(scan_id)},
#             {"$set": {"risk_analysis_task_id": task.id, "risk_analysis_queued_at": datetime.utcnow()}},
#         )
#         return jsonify({"success": True, "message": "Risk analysis triggered", "task_id": task.id, "scan_id": scan_id})
#     except Exception as e:
#         logger.error(f"Error triggering risk analysis: {e}")
#         return jsonify({"error": str(e)}), 500
