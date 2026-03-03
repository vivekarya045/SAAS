from celery import Celery
from pymongo import MongoClient
from hexstrike_manager import HexStrikeManager
import os
from dotenv import load_dotenv
import logging
from datetime import datetime
from typing import List, Dict
import redis
from utils.redis_log_handler import RedisLogHandler

# Load environment variables
load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Minimal Celery configuration for background task execution
celery_broker_url = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
app = Celery('hexstrike_tasks')
app.conf.broker_url = celery_broker_url
app.conf.result_backend = celery_broker_url
app.conf.task_serializer = 'json'
app.conf.accept_content = ['json']
app.conf.result_serializer = 'json'

# Redis & MongoDB connections
redis_client = redis.Redis.from_url(celery_broker_url, decode_responses=True)
mongo_uri = os.getenv('MONGO_URI', 'mongodb://mongo:27017/')
client = MongoClient(mongo_uri)
db = client["subdomain_scanner"]
# ==================== Main HexStrike Scanning Task ====================
@app.task(name='hexstrike_scan', bind=True)
def hexstrike_scan(self, scan_id: str, domain: str):
    """
    🚀 HexStrike AI-Powered Comprehensive Scan
    
    Intelligently orchestrates 3-level scanning with AI tool selection:
    - Level 1: Discovery (subfinder, amass, httpx, dnsx)
    - Level 2: Vulnerabilities (nuclei, ffuf, nikto)
    - Level 3: Deep Analysis (wpscan, sqlmap, wayback)
    """
    redis_handler = RedisLogHandler(redis_client, scan_id)
    redis_handler.setLevel(logging.INFO)
    task_logger = logging.getLogger('hexstrike_scan')
    task_logger.addHandler(redis_handler)
    
    try:
        task_logger.info(f"🚀 HexStrike scan started for {domain}")
        
        # Initialize HexStrike manager
        hexstrike_manager = HexStrikeManager(
            hexstrike_url=os.getenv('HEXSTRIKE_URL', 'http://hexstrike-server:8888')
        )
        
        # Update scan status
        db.scans.update_one(
            {"_id": scan_id},
            {"$set": {"status": "running", "started_at": datetime.utcnow()}}
        )
        
        # Execute full HexStrike scan with AI intelligence
        task_logger.info(f"🧠 Stage 1: AI analyzing domain {domain}...")
        task_logger.info(f"🔍 Stage 2: Discovering subdomains...")
        task_logger.info(f"⚡ Stage 3: AI selecting optimal tools...")
        results = hexstrike_manager.scan_all_subdomains_parallel(domain)
        
        if not results:
            raise Exception("HexStrike scan returned no results")
        
        # Store results in MongoDB one-by-one with progress logging
        stored = 0
        for result in results:
            if result.get('subdomain'):
                result.update({
                    'scan_id': scan_id,
                    'domain': domain,
                    'scanned_at': datetime.utcnow()
                })
                db.subdomain_results.insert_one(result)
                stored += 1
                sub = result.get('subdomain', '?')
                vulns = len(result.get('vulnerabilities', []))
                ports = len(result.get('open_ports', []) or result.get('ports', []))
                status_code = result.get('httpx_status_code', 0)
                task_logger.info(
                    f"💾 Stored [{stored}/{len(results)}] {sub} — "
                    f"HTTP {status_code} | {vulns} vulns | {ports} ports"
                )
        
        # Update scan completion
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "completed",
                    "completed_at": datetime.utcnow(),
                    "total_subdomains": len(results)
                }
            }
        )
        
        task_logger.info(f"✅ Scan completed: {len(results)} subdomains scanned")
        
        # Trigger risk analysis (DISABLED - Ollama too slow, ~2min per subdomain)
        # analyze_hexstrike_risks.delay(scan_id)
        
        # Mark risk analysis as completed immediately so SSE stream sends 'done'
        db.scans.update_one(
            {"_id": scan_id},
            {"$set": {"risk_analysis_completed": True}}
        )
        
        task_logger.removeHandler(redis_handler)
        return {"success": True, "scan_id": scan_id, "subdomains": len(results)}
        
    except Exception as e:
        task_logger.error(f"❌ Scan failed: {str(e)}")
        db.scans.update_one(
            {"_id": scan_id},
            {"$set": {"status": "failed", "error": str(e)}}
        )
        task_logger.removeHandler(redis_handler)
        raise


# ==================== HexStrike Risk Analysis Task ====================
@app.task(name='analyze_hexstrike_risks')
def analyze_hexstrike_risks(scan_id):
    """
    🧠 AI-Powered Risk Analysis using Ollama
    
    Analyzes all subdomains from completed scan with intelligent risk scoring.
    """
    redis_handler = RedisLogHandler(redis_client, scan_id)
    risk_logger = logging.getLogger('hexstrike_risks')
    risk_logger.addHandler(redis_handler)
    
    try:
        risk_logger.info(f"🧠 Risk analysis started for scan {scan_id}")
        
        from utils.ollama_risk_analyzer import analyze_batch_subdomains
        
        # Get subdomains to analyze
        subdomains = list(db.subdomain_results.find({
            "scan_id": scan_id,
            "subdomain": {"$exists": True}
        }).limit(500))
        
        if not subdomains:
            risk_logger.warning("No subdomains found for risk analysis")
            return {"analyzed": 0}
        
        # Analyze with Ollama AI
        risk_results = analyze_batch_subdomains(subdomains)
        
        # Store risk analysis
        for subdomain in subdomains:
            subdomain_name = subdomain.get('subdomain')
            if subdomain_name in risk_results:
                risk_analysis = risk_results[subdomain_name]
                db.subdomain_results.update_one(
                    {"scan_id": scan_id, "subdomain": subdomain_name},
                    {
                        "$set": {
                            "risk_analysis": risk_analysis,
                            "risk_score": risk_analysis.get('risk_score', 0),
                            "identified_risks": risk_analysis.get('identified_risks', []),
                            "recommended_fixes": risk_analysis.get('recommended_fixes', []),
                            "risk_analyzed_at": datetime.utcnow()
                        }
                    }
                )
        
        # Update scan with risk analysis completion
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "risk_analysis_completed": True,
                    "risk_analysis_count": len(risk_results),
                    "risk_analyzed_at": datetime.utcnow()
                }
            }
        )
        
        risk_logger.info(f"✅ Risk analysis completed for {len(risk_results)} subdomains")
        risk_logger.removeHandler(redis_handler)
        return {"analyzed": len(risk_results), "scan_id": scan_id}
        
    except Exception as e:
        risk_logger.error(f"❌ Risk analysis failed: {str(e)}")
        risk_logger.removeHandler(redis_handler)
        return {"error": str(e)}