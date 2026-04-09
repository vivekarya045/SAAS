"""
Celery task definitions for the Processing / Orchestration layer.

Workers import this module so Celery auto-discovers every @app.task.
"""

import os
import logging
from datetime import datetime
from typing import List, Dict

from celery import Celery
from pymongo import MongoClient
import redis

from utils.redis_log_handler import RedisLogHandler
from hexstrike_manager import HexStrikeManager

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

celery_broker_url = os.getenv("CELERY_BROKER_URL", "redis://redis:6379/0")

app = Celery("hexstrike_tasks")
app.conf.update(
    broker_url=celery_broker_url,
    result_backend=celery_broker_url,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
)

# Shared clients
redis_client = redis.Redis.from_url(celery_broker_url, decode_responses=True)
mongo_uri = os.getenv("MONGO_URI", "mongodb://mongo:27017/")
_mongo = MongoClient(mongo_uri)
db = _mongo["subdomain_scanner"]

# Alias so the gateway can import the Celery app as `celery_app`
celery_app = app


# ---------------------------------------------------------------------------
# HexStrike comprehensive scan
# ---------------------------------------------------------------------------
@app.task(name="hexstrike_scan", bind=True)
def hexstrike_scan(self, scan_id: str, domain: str):
    """HexStrike AI-powered scan: discover → AI tool selection → parallel scan."""
    redis_handler = RedisLogHandler(redis_client, scan_id)
    redis_handler.setLevel(logging.INFO)
    task_logger = logging.getLogger("hexstrike_scan")
    task_logger.addHandler(redis_handler)

    try:
        task_logger.info(f"HexStrike scan started for {domain}")

        hexstrike_manager = HexStrikeManager(
            hexstrike_url=os.getenv("HEXSTRIKE_URL", "http://scanning-engine:8888")
        )

        db.scans.update_one(
            {"_id": scan_id},
            {"$set": {"status": "running", "started_at": datetime.utcnow()}},
        )

        task_logger.info(f"Stage 1: AI analyzing domain {domain}...")
        task_logger.info("Stage 2: Discovering subdomains...")
        task_logger.info("Stage 3: AI selecting optimal tools...")
        results = hexstrike_manager.scan_all_subdomains_parallel(domain)

        if not results:
            raise Exception("HexStrike scan returned no results")

        stored = 0
        skipped_nxdomain = 0
        for result in results:
            if not result.get("subdomain"):
                continue
            # Skip NXDOMAIN / unresolvable subdomains — no useful data
            if result.get("nxdomain") or (
                result.get("httpx_status_code", 0) == 0
                and not result.get("dnsx_a")
                and not result.get("httpx_a")
                and result.get("httpx_title", "") in ("", "NXDOMAIN - Host Not Found", "Connection Failed")
            ):
                skipped_nxdomain += 1
                task_logger.info(
                    f"Skipped [{skipped_nxdomain}] {result.get('subdomain')} — NXDOMAIN/unresolvable"
                )
                continue

            result.update(
                {"scan_id": scan_id, "domain": domain, "scanned_at": datetime.utcnow()}
            )
            db.subdomain_results.insert_one(result)
            stored += 1
            nuclei_ran = bool((result.get("tool_outputs") or {}).get("nuclei"))
            nuclei_vulns = len([v for v in (result.get("vulnerabilities") or []) if isinstance(v, dict) and v.get("tool") == "nuclei"])
            sqlmap_state = "SKIPPED" if (result.get("sqlmap") or {}).get("skipped") else "RUN"
            wpscan_state = "SKIPPED" if (result.get("wpscan") or {}).get("skipped") else "RUN"
            task_logger.info(
                f"Stored [{stored}/{len(results)}] {result.get('subdomain')} — "
                f"HTTP {result.get('httpx_status_code', 0)} | "
                f"{len(result.get('vulnerabilities', []))} vulns | "
                f"{len(result.get('open_ports', []) or result.get('ports', []))} ports | "
                f"Nuclei:{'RUN' if nuclei_ran else 'NO-OUTPUT'}({nuclei_vulns}) | "
                f"SQLMap:{sqlmap_state} | WPScan:{wpscan_state}"
            )

        if skipped_nxdomain > 0:
            task_logger.info(f"Filtered out {skipped_nxdomain} NXDOMAIN/unresolvable subdomains")

        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "completed",
                    "completed_at": datetime.utcnow(),
                    "total_subdomains": stored,
                    "risk_analysis_completed": True,
                }
            },
        )

        task_logger.info(f"Scan completed: {len(results)} subdomains scanned")
        task_logger.removeHandler(redis_handler)
        return {"success": True, "scan_id": scan_id, "subdomains": len(results)}

    except Exception as e:
        task_logger.error(f"Scan failed: {str(e)}")
        db.scans.update_one({"_id": scan_id}, {"$set": {"status": "failed", "error": str(e)}})
        task_logger.removeHandler(redis_handler)
        raise


# ---------------------------------------------------------------------------
# Levelwise parallel scan
# ---------------------------------------------------------------------------
@app.task(name="levelwise_parallel_scan", bind=True)
def levelwise_parallel_scan(self, scan_id: str, domain: str):
    """Level-by-level parallel scanning across all subdomains."""
    redis_handler = RedisLogHandler(redis_client, scan_id)
    redis_handler.setLevel(logging.INFO)
    task_logger = logging.getLogger("levelwise_scan")
    task_logger.addHandler(redis_handler)

    try:
        task_logger.info(f"Levelwise scan started for {domain}")
        db.scans.update_one(
            {"_id": scan_id},
            {"$set": {"status": "running", "started_at": datetime.utcnow()}},
        )

        hexstrike_manager = HexStrikeManager(
            hexstrike_url=os.getenv("HEXSTRIKE_URL", "http://scanning-engine:8888")
        )

        results = hexstrike_manager.scan_all_subdomains_parallel(domain)

        if not results:
            raise Exception("Levelwise scan returned no results")

        stored = 0
        for result in results:
            if not result.get("subdomain"):
                continue
            # Skip NXDOMAIN / unresolvable subdomains
            if result.get("nxdomain") or (
                result.get("httpx_status_code", 0) == 0
                and not result.get("dnsx_a")
                and not result.get("httpx_a")
                and result.get("httpx_title", "") in ("", "NXDOMAIN - Host Not Found", "Connection Failed")
            ):
                continue

            result.update({"scan_id": scan_id, "domain": domain, "scanned_at": datetime.utcnow()})
            db.subdomain_results.insert_one(result)
            stored += 1

        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "completed",
                    "completed_at": datetime.utcnow(),
                    "total_subdomains": stored,
                    "levels_completed": 3,
                }
            },
        )

        task_logger.info(f"Levelwise scan completed: {len(results)} subdomains")
        task_logger.removeHandler(redis_handler)
        return {"success": True, "scan_id": scan_id, "subdomains": len(results)}

    except Exception as e:
        task_logger.error(f"Levelwise scan failed: {str(e)}")
        db.scans.update_one({"_id": scan_id}, {"$set": {"status": "failed", "error": str(e)}})
        task_logger.removeHandler(redis_handler)
        raise


# ---------------------------------------------------------------------------
# Ultra-fast parallel scan
# ---------------------------------------------------------------------------
@app.task(name="hexstrike_ultra_parallel_scan", bind=True)
def hexstrike_ultra_parallel_scan(self, scan_id: str, domain: str):
    """Ultra-fast parallel scan — delegates to HexStrike with max concurrency."""
    return hexstrike_scan(scan_id, domain)


# ---------------------------------------------------------------------------
# AI risk analysis (Ollama) — DISABLED: risk is calculated locally for now.
# Uncomment when Ollama integration is ready for production.
# ---------------------------------------------------------------------------
# @app.task(name="analyze_hexstrike_risks")
# def analyze_hexstrike_risks(scan_id: str):
#     """Batch AI risk analysis using Ollama/Mistral for a completed scan."""
#     redis_handler = RedisLogHandler(redis_client, scan_id)
#     risk_logger = logging.getLogger("hexstrike_risks")
#     risk_logger.addHandler(redis_handler)
#
#     try:
#         risk_logger.info(f"Risk analysis started for scan {scan_id}")
#         from utils.ollama_risk_analyzer import analyze_batch_subdomains
#
#         subdomains = list(
#             db.subdomain_results.find(
#                 {"scan_id": scan_id, "subdomain": {"$exists": True}}
#             ).limit(500)
#         )
#
#         if not subdomains:
#             risk_logger.warning("No subdomains found for risk analysis")
#             return {"analyzed": 0}
#
#         risk_results = analyze_batch_subdomains(subdomains)
#
#         for sub in subdomains:
#             name = sub.get("subdomain")
#             if name in risk_results:
#                 analysis = risk_results[name]
#                 db.subdomain_results.update_one(
#                     {"scan_id": scan_id, "subdomain": name},
#                     {
#                         "$set": {
#                             "risk_analysis": analysis,
#                             "risk_score": analysis.get("risk_score", 0),
#                             "identified_risks": analysis.get("identified_risks", []),
#                             "recommended_fixes": analysis.get("recommended_fixes", []),
#                             "risk_analyzed_at": datetime.utcnow(),
#                         }
#                     },
#                 )
#
#         db.scans.update_one(
#             {"_id": scan_id},
#             {
#                 "$set": {
#                     "risk_analysis_completed": True,
#                     "risk_analysis_count": len(risk_results),
#                     "risk_analyzed_at": datetime.utcnow(),
#                 }
#             },
#         )
#
#         risk_logger.info(f"Risk analysis completed for {len(risk_results)} subdomains")
#         risk_logger.removeHandler(redis_handler)
#         return {"analyzed": len(risk_results), "scan_id": scan_id}
#
#     except Exception as e:
#         risk_logger.error(f"Risk analysis failed: {str(e)}")
#         risk_logger.removeHandler(redis_handler)
#         return {"error": str(e)}


# ---------------------------------------------------------------------------
# Ollama readiness helper — DISABLED
# ---------------------------------------------------------------------------
# @app.task(name="ensure_ollama_ready")
# def ensure_ollama_ready():
#     """Ensure Ollama model is pulled and ready."""
#     try:
#         from utils.ollama_risk_analyzer import ensure_model_pulled
#         ensure_model_pulled()
#         return {"status": "ready"}
#     except Exception as e:
#         logger.warning(f"Ollama readiness check failed: {e}")
#         return {"status": "error", "message": str(e)}


# ---------------------------------------------------------------------------
# Batch risk analysis (alias) — DISABLED
# ---------------------------------------------------------------------------
# @app.task(name="analyze_hexstrike_results_risk")
# def analyze_hexstrike_results_risk(scan_id: str):
#     """Alias for analyze_hexstrike_risks — used by the trigger-risk-analysis endpoint."""
#     return analyze_hexstrike_risks(scan_id)
