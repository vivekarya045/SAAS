from celery import Celery
from pymongo import MongoClient
from utils.scanner_task_runner import run_scan_once
from celery.schedules import crontab
import os
from dotenv import load_dotenv
import logging
import time
from datetime import datetime
# from hexstrike_manager import HexStrikeManager, AsyncHexStrikeManager  # File removed during cleanup
# from fast_parallel_scanner import UltraFastScanner, AsyncUltraFastScanner, run_async_ultra_fast_scan  # File removed during cleanup
from levelwise_parallel_executor import LevelwiseParallelExecutor
# from hexstrike_parallel_scanner import HexStrikeParallelScanner  # File removed during cleanup
import asyncio
from typing import List, Dict, Optional
from bson import ObjectId
import subprocess
import json

logger = logging.getLogger(__name__)

# Load dotenv for local development
load_dotenv()

# Celery broker can be configured via env; default to a redis service hostname
broker_url = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
result_backend = os.getenv('CELERY_RESULT_BACKEND', 'redis://redis:6379/0')
app = Celery("scanner_tasks", broker=broker_url, backend=result_backend)
app.conf.timezone = os.getenv('TZ', 'Asia/Kolkata')

# MongoDB connection - prefer env value, otherwise use docker `mongo` host
mongo_uri = os.getenv('MONGO_URI', 'mongodb://mongo:27017/')
client = MongoClient(mongo_uri)
db = client["subdomain_scanner"]
collection = db["scan_results_subfinder"]

# Initialize HexStrike Manager - COMMENTED OUT (File removed during cleanup)
# hexstrike = HexStrikeManager(
#     hexstrike_url=os.getenv('HEXSTRIKE_URL', 'http://localhost:8888')
# )

@app.task(name="periodic_subdomain_scan")
def periodic_subdomain_scan(domain=None):
    """
    Scan a domain for subdomains. 
    If domain is not provided, uses AUTO_SCAN_DOMAIN from environment.
    """
    if not domain:
        domain = os.getenv('AUTO_SCAN_DOMAIN', 'iitm.ac.in')
    return run_scan_once(domain, collection)


# OLD FUNCTIONS COMMENTED OUT - Files removed during cleanup for pure HexStrike dependency

# @app.task(name='tasks.hexstrike_parallel_scan', bind=True)
# def hexstrike_parallel_scan(self, scan_id: str, domain: str, scan_type: str = "comprehensive"):
#     """Execute parallel vulnerability scan using HexStrike AI - DISABLED"""
#     logger.info(f"Function disabled - files removed during cleanup for pure HexStrike")
#     return {"error": "Function disabled - use levelwise_parallel_scan instead", "scan_id": scan_id}

# @app.task(name='tasks.hexstrike_async_scan', bind=True)
# def hexstrike_async_scan(self, scan_id: str, domain: str, subdomains: List[str]):
#     """Async HexStrike scan - DISABLED"""
#     logger.info(f"Function disabled - files removed during cleanup for pure HexStrike")
#     return {"error": "Function disabled - use levelwise_parallel_scan instead", "scan_id": scan_id}

# @app.task(name='tasks.ultra_fast_scan', bind=True)
# def ultra_fast_scan(self, scan_id: str, domain: str, subdomains: Optional[List[str]] = None):
#     """Ultra fast scan - DISABLED"""
#     logger.info(f"Function disabled - files removed during cleanup for pure HexStrike")
#     return {"error": "Function disabled - use levelwise_parallel_scan instead", "scan_id": scan_id}

# @app.task(name='tasks.async_ultra_fast_scan', bind=True)
# def async_ultra_fast_scan(self, scan_id: str, domain: str, subdomains: List[str]):
#     """Async ultra fast scan - DISABLED"""
#     logger.info(f"Function disabled - files removed during cleanup for pure HexStrike")
#     return {"error": "Function disabled - use levelwise_parallel_scan instead", "scan_id": scan_id}

# @app.task(name='tasks.hexstrike_ultra_parallel_scan', bind=True)
# def hexstrike_ultra_parallel_scan(self, scan_id: str, domain: str):
#     """HexStrike ultra parallel scan - DISABLED"""
#     logger.info(f"Function disabled - files removed during cleanup for pure HexStrike")
#     return {"error": "Function disabled - use levelwise_parallel_scan instead", "scan_id": scan_id}


# MAIN WORKING FUNCTION - PURE HEXSTRIKE USING LEVELWISE PARALLEL EXECUTOR
            subdomain = result.get("subdomain")
            vulns = result.get("vulnerabilities", [])
            ports = result.get("ports", [])
            
            total_vulns += len(vulns)
            total_ports += len(ports)
            
            # Store subdomain result
            db.subdomain_results.insert_one({
                "scan_id": scan_id,
                "subdomain": subdomain,
                "vulnerabilities": vulns,
                "ports": ports,
                "technologies": result.get("technologies", []),
                "tools_executed": result.get("tools_executed", []),
                "timestamp": datetime.utcnow()
            })
            
            all_subdomains.append({
                "subdomain": subdomain,
                "vuln_count": len(vulns),
                "port_count": len(ports),
                "risk_score": calculate_risk_score(vulns)
            })
        
        # Update scan with final results
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "completed",
                    "completed_at": datetime.utcnow(),
                    "total_subdomains": len(results),
                    "total_vulnerabilities": total_vulns,
                    "total_ports": total_ports,
                    "subdomains": all_subdomains,
                    "scan_engine": "hexstrike-ai"
                }
            }
        )
        
        logger.info(f"✓ Scan completed: {len(results)} subdomains, {total_vulns} vulnerabilities")
        
        return {
            "success": True,
            "scan_id": scan_id,
            "total_subdomains": len(results),
            "total_vulnerabilities": total_vulns
        }
        
    except Exception as e:
        logger.error(f"Scan failed: {e}")
        db.scans.update_one(
            {"_id": scan_id},
            {"$set": {"status": "failed", "error": str(e)}}
        )
        raise


@app.task(name='tasks.hexstrike_async_scan', bind=True)
def hexstrike_async_scan(self, scan_id: str, domain: str, subdomains: List[str]):
    """
    Ultra-fast async parallel scan using asyncio
    """
    logger.info(f"Starting async HexStrike scan for {domain}")
    
    try:
        # Initialize async manager
        async_hexstrike = AsyncHexStrikeManager()
        
        # Run async scan
        loop = asyncio.get_event_loop()
        results = loop.run_until_complete(
            async_hexstrike.scan_all_subdomains_async(domain, subdomains)
        )
        
        # Process results
        total_vulns = 0
        total_ports = 0
        
        for result in results:
            subdomain = result.get("subdomain")
            vulns = result.get("vulnerabilities", [])
            ports = result.get("ports", [])
            
            total_vulns += len(vulns)
            total_ports += len(ports)
            
            db.subdomain_results.insert_one({
                "scan_id": scan_id,
                "subdomain": subdomain,
                "vulnerabilities": vulns,
                "ports": ports,
                "tools_executed": result.get("tools_executed", []),
                "timestamp": datetime.utcnow()
            })
        
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "completed",
                    "completed_at": datetime.utcnow(),
                    "total_subdomains": len(results),
                    "total_vulnerabilities": total_vulns,
                    "scan_engine": "hexstrike-ai-async"
                }
            }
        )
        
        logger.info(f"✓ Async scan completed: {len(results)} subdomains")
        
        return {"success": True, "results": len(results)}
        
    except Exception as e:
        logger.error(f"Async scan failed: {e}")
        raise


def calculate_risk_score(vulnerabilities: List[Dict]) -> float:
    """Calculate risk score based on vulnerabilities"""
    severity_scores = {
        "critical": 10.0,
        "high": 7.5,
        "medium": 5.0,
        "low": 2.5,
        "info": 1.0
    }
    
    total_score = sum(
        severity_scores.get(v.get("severity", "info"), 1.0)
        for v in vulnerabilities
    )
    
    return round(total_score, 2)


# ============================================================
# ULTRA-FAST PARALLEL SCANNING TASKS (66-100x Faster!)
# ============================================================

@app.task(name='tasks.ultra_fast_scan', bind=True)
def ultra_fast_scan(self, scan_id: str, domain: str, subdomains: Optional[List[str]] = None):
    """
    Ultra-fast parallel scan using new engine
    Completes 100 subdomains in ~15 minutes (vs 1000 minutes sequential)
    
    Performance:
    - 50 subdomains scanned in parallel
    - 10 tools per subdomain in parallel
    - Total speedup: 66-100x faster than sequential
    
    Args:
        scan_id: MongoDB scan document ID
        domain: Target domain
        subdomains: Optional pre-discovered subdomains list
    """
    logger.info(f"🚀 Starting ULTRA-FAST scan for {domain} (scan_id: {scan_id})")
    
    try:
        # Update status to running
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "running",
                    "started_at": datetime.utcnow(),
                    "scan_engine": "ultra-fast-parallel",
                    "progress": 0
                }
            }
        )
        
        # Initialize ultra-fast scanner
        scanner = UltraFastScanner(
            max_subdomains_parallel=50,  # 50 subdomains at once
            max_tools_parallel=10         # 10 tools per subdomain
        )
        
        # Execute ultra-fast scan
        logger.info(f"📊 Executing ultra-fast parallel scan...")
        results = scanner.scan_all_subdomains_ultra_fast(domain, subdomains)
        
        # Store results in MongoDB
        logger.info(f"💾 Storing {len(results['results'])} subdomain results...")
        for idx, subdomain_result in enumerate(results["results"]):
            db.subdomain_results.insert_one({
                "scan_id": scan_id,
                "subdomain": subdomain_result["subdomain"],
                "vulnerabilities": subdomain_result.get("vulnerabilities", []),
                "ports": subdomain_result.get("ports", []),
                "technologies": subdomain_result.get("technologies", []),
                "scan_duration": subdomain_result.get("scan_duration", 0),
                "tools_executed": subdomain_result.get("tools_executed", []),
                "status": subdomain_result.get("status", "completed"),
                "timestamp": datetime.utcnow()
            })
            
            # Update progress every 10 subdomains
            if (idx + 1) % 10 == 0:
                progress = int((idx + 1) / len(results['results']) * 100)
                db.scans.update_one(
                    {"_id": scan_id},
                    {"$set": {"progress": progress}}
                )
        
        # Calculate risk score
        all_vulns = []
        for result in results["results"]:
            all_vulns.extend(result.get("vulnerabilities", []))
        
        risk_score = calculate_risk_score(all_vulns)
        
        # Update scan with summary and completion
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "completed",
                    "completed_at": datetime.utcnow(),
                    "execution_time": results["execution_time"],
                    "summary": results["summary"],
                    "total_subdomains": results["summary"]["total_subdomains"],
                    "total_vulnerabilities": results["summary"]["total_vulns"],
                    "total_ports": results["summary"]["total_ports"],
                    "severity_breakdown": results["summary"]["severity_breakdown"],
                    "risk_score": risk_score,
                    "success_rate": results["summary"]["success_rate"],
                    "progress": 100
                }
            }
        )
        
        logger.info(f"✅ Ultra-fast scan completed in {results['execution_time']:.1f}s ({results['execution_time']/60:.1f} min)")
        logger.info(f"📊 Results: {results['summary']['total_subdomains']} subdomains, {results['summary']['total_vulns']} vulnerabilities")
        
        return {
            "success": True,
            "scan_id": scan_id,
            "execution_time": results["execution_time"],
            "summary": results["summary"]
        }
        
    except Exception as e:
        logger.error(f"❌ Ultra-fast scan failed: {e}", exc_info=True)
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "failed",
                    "error": str(e),
                    "failed_at": datetime.utcnow()
                }
            }
        )
        raise


@app.task(name='tasks.async_ultra_fast_scan', bind=True)
def async_ultra_fast_scan(self, scan_id: str, domain: str, subdomains: List[str]):
    """
    Async version - MAXIMUM SPEED!
    Completes 200 subdomains in ~20 minutes
    
    Uses asyncio and aiohttp for 100 concurrent HTTP requests
    Perfect for large-scale subdomain enumeration
    
    Args:
        scan_id: MongoDB scan document ID
        domain: Target domain
        subdomains: Pre-discovered subdomains list (required for async)
    """
    logger.info(f"🚀 Starting ASYNC ULTRA-FAST scan for {domain} ({len(subdomains)} subdomains)")
    
    try:
        # Update status
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "running",
                    "started_at": datetime.utcnow(),
                    "scan_engine": "async-ultra-fast",
                    "progress": 0
                }
            }
        )
        
        # Initialize async scanner
        scanner = AsyncUltraFastScanner(max_concurrent=100)
        
        # Run async scan using asyncio
        logger.info(f"📊 Executing async ultra-fast scan with 100 concurrent connections...")
        loop = asyncio.get_event_loop()
        results = loop.run_until_complete(
            scanner.scan_all_async(domain, subdomains)
        )
        
        # Store results
        logger.info(f"💾 Storing {len(results['results'])} subdomain results...")
        for idx, result in enumerate(results["results"]):
            db.subdomain_results.insert_one({
                "scan_id": scan_id,
                "subdomain": result["subdomain"],
                "http_status": result.get("http_status"),
                "https_status": result.get("https_status"),
                "technologies": result.get("technologies", []),
                "vulnerabilities": result.get("vulnerabilities", []),
                "status": result.get("status", "completed"),
                "timestamp": datetime.utcnow()
            })
            
            # Update progress
            if (idx + 1) % 20 == 0:
                progress = int((idx + 1) / len(results['results']) * 100)
                db.scans.update_one(
                    {"_id": scan_id},
                    {"$set": {"progress": progress}}
                )
        
        # Update scan completion
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "completed",
                    "completed_at": datetime.utcnow(),
                    "execution_time": results["execution_time"],
                    "summary": results["summary"],
                    "total_subdomains": results["summary"]["total_subdomains"],
                    "accessible_http": results["summary"]["accessible_http"],
                    "accessible_https": results["summary"]["accessible_https"],
                    "progress": 100
                }
            }
        )
        
        logger.info(f"✅ Async scan completed in {results['execution_time']:.1f}s ({results['execution_time']/60:.1f} min)")
        logger.info(f"📊 Scanned {len(results['results'])} subdomains")
        
        return {
            "success": True,
            "scan_id": scan_id,
            "count": len(results["results"]),
            "execution_time": results["execution_time"]
        }
        
    except Exception as e:
        logger.error(f"❌ Async scan failed: {e}", exc_info=True)
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "failed",
                    "error": str(e),
                    "failed_at": datetime.utcnow()
                }
            }
        )
        raise


@app.task(name='tasks.levelwise_parallel_scan', bind=True)
def levelwise_parallel_scan(self, scan_id: str, domain: str, scan_mode: str = 'subfinder'):
    """
    Execute levelwise parallel scan with HexStrike intelligence (DUAL-MODE)
    
    Modes:
    - subfinder: Fast, passive, stealthy (5-10 min)
    - knockpy: Deep, aggressive, comprehensive (15-30 min)
    
    Intelligence: HexStrike-powered command selection (NO COHERE)
    
    Execution Strategy:
    - Level 1: ALL subdomains execute in parallel
    - Level 2: ALL subdomains execute in parallel
    - Level 3: ALL subdomains execute in parallel
    
    Architecture: Queue-based, lightweight (5 workers)
    """
    logger.info(f"🚀 Starting HexStrike {scan_mode.upper()} mode levelwise scan for {domain}")
    start_time = time.time()
    
    try:
        # Update scan status
        db.scans.update_one(
            {"_id": scan_id},
            {"$set": {
                "status": "running",
                "started_at": datetime.utcnow(),
                "current_phase": "discovery"
            }}
        )
        
        # Step 1: Discover subdomains (includes DNSx and HTTPx)
        logger.info("🔍 Step 1/4: Discovering subdomains...")
        subdomains = discover_subdomains_fast(domain)
        
        logger.info(f"✅ Found {len(subdomains)} alive subdomains")
        
        # Update to scanning phase
        db.scans.update_one(
            {"_id": scan_id},
            {"$set": {
                "current_phase": "scanning",
                "phase_details.alive": len(subdomains),
                "total_subdomains": len(subdomains)
            }}
        )
        
        # Step 2: Initialize HexStrike-powered executor (lightweight + mode-aware)
        executor = LevelwiseParallelExecutor(
            max_levels=3,
            max_parallel_subdomains=30,  # Conservative for stability
            hexstrike_url=os.getenv('HEXSTRIKE_URL', 'http://hexstrike-server:8888'),
            scan_mode=scan_mode  # ⚡ DUAL-MODE: 'subfinder' or 'knockpy'
        )
        
        # Step 3: Execute levelwise parallel scan with HexStrike intelligence
        # Results are now stored DURING execution (streaming), not at the end
        results = executor.execute_levelwise_scan(scan_id, domain, subdomains)
        
        logger.info(f"✅ Levelwise scan completed - results already stored in DB")
        
        # Extract execution time from results
        execution_time = results.get('execution_time', time.time() - start_time)
        total_subdomains = results.get('total_subdomains', len(subdomains))
        levels_completed = results.get('levels_completed', 3)
        
        # Build summary
        summary = {
            'execution_time': execution_time,
            'total_subdomains': total_subdomains,
            'levels_completed': levels_completed,
            'total_commands': 0,  # Will be counted from DB
            'total_vulnerabilities': 0  # Will be counted from DB
        }
        
        # Count commands and vulnerabilities from DB
        try:
            pipeline = [
                {'$match': {'scan_id': scan_id}},
                {'$group': {
                    '_id': None,
                    'total_commands': {'$sum': {'$size': '$commands'}},
                    'total_vulnerabilities': {'$sum': {'$size': '$vulnerabilities'}}
                }}
            ]
            stats = list(db.subdomain_results.aggregate(pipeline, maxTimeMS=5000))
            if stats:
                summary['total_commands'] = stats[0].get('total_commands', 0)
                summary['total_vulnerabilities'] = stats[0].get('total_vulnerabilities', 0)
        except:
            pass
        
        # Step 5: Update scan with summary
        db.scans.update_one(
            {"_id": scan_id},
            {
                "$set": {
                    "status": "completed",
                    "completed_at": datetime.utcnow(),
                    "execution_time": execution_time,
                    "summary": summary,
                    "scan_method": "levelwise_parallel"
                }
            }
        )
        
        logger.info(f"✅ Levelwise scan completed in {execution_time:.1f}s")
        
        return {"success": True, "results": summary}
        
    except Exception as e:
        logger.error(f"Levelwise scan failed: {e}", exc_info=True)
        db.scans.update_one(
            {"_id": scan_id},
            {"$set": {"status": "failed", "error": str(e)}}
        )
        raise


def discover_subdomains_fast(domain: str) -> List[Dict[str, any]]:
    """
    Fast subdomain discovery with parallel tools
    
    Returns:
        List of subdomain dictionaries with url, ip, status_code, technologies
    """
    from concurrent.futures import ThreadPoolExecutor
    
    subdomains = set()
    
    def run_subfinder():
        try:
            cmd = f"subfinder -d {domain} -all -silent"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
            return [line.strip() for line in result.stdout.split('\n') if line.strip()]
        except:
            logger.warning("Subfinder failed")
            return []
    
    def run_amass():
        try:
            cmd = f"amass enum -passive -d {domain} -timeout 2"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=90)
            return [line.strip() for line in result.stdout.split('\n') if line.strip()]
        except:
            logger.warning("Amass failed")
            return []
    
    # Run discovery tools in parallel
    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(run_subfinder),
            executor.submit(run_amass)
        ]
        
        for future in futures:
            try:
                discovered = future.result(timeout=120)
                subdomains.update(discovered)
                logger.info(f"Discovery tool found {len(discovered)} subdomains")
            except Exception as e:
                logger.warning(f"Discovery tool failed: {e}")
    
    # Verify alive with httpx
    if subdomains:
        temp_file = "/tmp/subdomains.txt"
        with open(temp_file, 'w') as f:
            f.write('\n'.join(subdomains))
        
        try:
            cmd = f"httpx -l {temp_file} -silent -threads 100 -timeout 5 -json"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
            
            alive_subdomains = []
            for line in result.stdout.split('\n'):
                if line.strip():
                    try:
                        data = json.loads(line)
                        url = data.get('host', data.get('url', '')).replace('https://', '').replace('http://', '')
                        if url:
                            alive_subdomains.append({
                                'url': url,
                                'ip': data.get('a', [''])[0] if data.get('a') else '',
                                'status_code': data.get('status_code'),
                                'technologies': data.get('tech', [])
                            })
                    except json.JSONDecodeError:
                        pass
            
            logger.info(f"✅ {len(alive_subdomains)} subdomains are alive")
            return alive_subdomains
        except Exception as e:
            logger.warning(f"httpx verification failed: {e}")
    
    # Fallback: return all discovered
    logger.info(f"✅ Returning {len(subdomains)} discovered subdomains (not verified)")
    return [{'url': sub} for sub in subdomains]


@app.task(name='tasks.hexstrike_ultra_parallel_scan', bind=True)
def hexstrike_ultra_parallel_scan(self, scan_id: str, domain: str):
    """
    Ultra-fast parallel scan using HexStrike
    
    Execution:
    - ALL subdomains execute simultaneously
    - NO Cohere dependency
    - Bulk database operations
    - HexStrike intelligent tool selection
    
    Performance: 50x faster than sequential
    """
    logger.info(f"🚀 Starting HexStrike ultra-parallel scan for {domain}")
    
    try:
        # Initialize scanner
        scanner = HexStrikeParallelScanner(
            hexstrike_url=os.getenv('HEXSTRIKE_URL', 'http://hexstrike-server:8888'),
            mongo_uri=mongo_uri
        )
        
        # Execute complete parallel scan
        result = scanner.execute_full_scan(scan_id, domain)
        
        logger.info(f"✅ Scan completed successfully")
        
        return result
        
    except Exception as e:
        logger.error(f"❌ Scan failed: {e}", exc_info=True)
        raise


# Scheduled scan configuration - Change timing here
app.conf.beat_schedule = {
    'run-auto-scan-daily': {
        'task': 'periodic_subdomain_scan',
        'schedule': crontab(minute=0, hour=9),  # 9:00 AM IST - Change as needed
        # Examples:
        # Every 6 hours: crontab(minute=0, hour='*/6')
        # Twice daily: Add another entry with different time
        # Weekdays only: crontab(minute=0, hour=9, day_of_week='1-5')
    }
}

