#!/usr/bin/env python3
"""
Quick script to verify risk analysis data in MongoDB
"""

from pymongo import MongoClient
import json
from datetime import datetime

# Connect to MongoDB
client = MongoClient("mongodb://mongo-db:27017/")
db = client.vulnerability_scanner

print("=" * 60)
print("RISK ANALYSIS DATA VERIFICATION")
print("=" * 60)

# Find latest scan (any status)
scan = db.scans.find_one(
    {},
    sort=[("created_at", -1)]
)

if not scan:
    print("\n❌ No scans found in database")
    exit(1)

scan_id = str(scan['_id'])
print(f"\n✅ Latest Scan:")
print(f"   Scan ID: {scan_id}")
print(f"   Domain: {scan.get('domain', 'N/A')}")
print(f"   Status: {scan.get('status', 'N/A')}")
print(f"   Created: {scan.get('created_at', 'N/A')}")
print(f"   Completed: {scan.get('completed_at', 'N/A')}")
print(f"   Risk Analysis Completed: {scan.get('risk_analysis_completed', False)}")

if scan.get('risk_analysis_completed'):
    print(f"   Risk Analysis Completed At: {scan.get('risk_analysis_completed_at', 'N/A')}")

# Check subdomain results
print(f"\n{'=' * 60}")
print("SUBDOMAIN RISK ANALYSIS DATA")
print("=" * 60)

subdomains = list(db.subdomain_results.find({"scan_id": scan_id}))
print(f"\nTotal Subdomains: {len(subdomains)}")

for i, sub in enumerate(subdomains, 1):
    print(f"\n📍 Subdomain {i}/{len(subdomains)}: {sub.get('subdomain', 'N/A')}")
    print(f"   Risk Score: {sub.get('risk_score', 'NOT SET')}")
    
    if sub.get('risk_summary'):
        summary = sub['risk_summary']
        print(f"   Risk Summary: {summary[:80]}...")
    else:
        print(f"   Risk Summary: NOT SET")
    
    if sub.get('identified_risks'):
        print(f"   Identified Risks ({len(sub['identified_risks'])}):")
        for risk in sub['identified_risks'][:3]:
            print(f"      - {risk}")
        if len(sub['identified_risks']) > 3:
            print(f"      ... and {len(sub['identified_risks']) - 3} more")
    else:
        print(f"   Identified Risks: NOT SET")
    
    if sub.get('recommended_fixes'):
        print(f"   Recommended Fixes ({len(sub['recommended_fixes'])}):")
        for fix in sub['recommended_fixes'][:2]:
            print(f"      - {fix}")
        if len(sub['recommended_fixes']) > 2:
            print(f"      ... and {len(sub['recommended_fixes']) - 2} more")
    else:
        print(f"   Recommended Fixes: NOT SET")
    
    if sub.get('risk_analyzed_at'):
        print(f"   Analyzed At: {sub['risk_analyzed_at']}")

print(f"\n{'=' * 60}")

# Summary
has_risk_data = all(sub.get('risk_score') is not None for sub in subdomains)
if has_risk_data:
    print("✅ ALL SUBDOMAINS HAVE RISK ANALYSIS DATA")
else:
    no_risk = sum(1 for sub in subdomains if sub.get('risk_score') is None)
    print(f"⚠️  {no_risk}/{len(subdomains)} subdomains MISSING risk data")

print("=" * 60)
