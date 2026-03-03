#!/usr/bin/env python3
"""
Debug script to verify entire risk analysis flow
"""

from pymongo import MongoClient
import json

client = MongoClient('mongodb://mongo:27017/')
db = client.subdomain_scanner

# Get latest scan
scan = db.scans.find_one({}, sort=[('created_at', -1)])

if not scan:
    print("❌ No scans found in database")
    exit(1)

scan_id = scan['_id']
print("="*70)
print(f"📊 SCAN: {scan.get('domain')}")
print(f"   ID: {scan_id}")
print(f"   Status: {scan.get('status')}")
print(f"   Risk Analysis Completed: {scan.get('risk_analysis_completed', False)}")
print("="*70)

# Get all subdomains
subs = list(db.subdomain_results.find({"scan_id": scan_id}))
print(f"\n📍 Total Subdomains: {len(subs)}\n")

for sub in subs:
    print(f"\n🔹 {sub.get('subdomain')}")
    print(f"   ├─ risk_score: {sub.get('risk_score', '❌ MISSING')}")
    print(f"   ├─ risk_summary: {'✅ EXISTS' if sub.get('risk_summary') else '❌ MISSING'}")
    print(f"   ├─ identified_risks: {len(sub.get('identified_risks', []))} items")
    print(f"   ├─ recommended_fixes: {len(sub.get('recommended_fixes', []))} items")
    print(f"   ├─ risk_analysis (nested object): {'✅ EXISTS' if sub.get('risk_analysis') else '❌ MISSING'}")
    print(f"   └─ risk_analyzed_at: {'✅ EXISTS' if sub.get('risk_analyzed_at') else '❌ MISSING'}")
    
    # Check nested object keys
    if sub.get('risk_analysis'):
        keys = list(sub['risk_analysis'].keys())
        print(f"       Nested object keys: {keys}")

print("\n" + "="*70)
print("✅ If all subdomains show ✅ for required fields, API will work!")
print("="*70)
