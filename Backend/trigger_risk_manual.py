#!/usr/bin/env python3
"""
Manually trigger risk analysis for a completed scan (bypasses JWT auth).
Run this from Backend directory: python trigger_risk_manual.py
"""

from tasks import app, analyze_hexstrike_results_risk
from models import db
import sys

def trigger_risk_for_latest_scan():
    """Trigger risk analysis for the latest completed scan"""
    print("🔍 Finding latest completed scan...")
    
    # Get latest completed scan
    latest_scan = db.scans.find_one(
        {"status": "completed"},
        sort=[("completed_at", -1)]
    )
    
    if not latest_scan:
        print("❌ No completed scans found")
        return
    
    scan_id = str(latest_scan['_id'])
    domain = latest_scan.get('domain', 'Unknown')
    
    print(f"✅ Found scan: {scan_id}")
    print(f"   Domain: {domain}")
    print(f"   Completed: {latest_scan.get('completed_at')}")
    
    # Check if already analyzed
    if latest_scan.get('risk_analysis_completed'):
        print(f"⚠️  Risk analysis already completed at {latest_scan.get('risk_analysis_at')}")
        response = input("   Re-run analysis? (y/n): ")
        if response.lower() != 'y':
            print("❌ Cancelled")
            return
    
    # Count subdomains
    subdomain_count = db.subdomain_results.count_documents({"scan_id": scan_id})
    print(f"📊 Found {subdomain_count} subdomains to analyze")
    
    if subdomain_count == 0:
        print("❌ No subdomains found for this scan")
        return
    
    print(f"\n🧠 Triggering Ollama risk analysis...")
    
    # Trigger Celery task
    task = analyze_hexstrike_results_risk.delay(scan_id)
    
    print(f"✅ Task queued: {task.id}")
    print(f"⏳ Analyzing {subdomain_count} subdomains with Ollama...")
    print(f"\nThis may take 2-5 minutes depending on subdomain count.")
    print(f"Check Celery worker logs with: docker logs celery-worker -f")
    print(f"\n📊 Once complete, refresh your browser to see risk analysis in subdomain cards!")

if __name__ == "__main__":
    try:
        trigger_risk_for_latest_scan()
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
