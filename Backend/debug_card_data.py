#!/usr/bin/env python3
"""Debug script to verify what API returns vs what's in DB"""

from pymongo import MongoClient
import json

client = MongoClient('mongodb://mongo:27017/')
db = client.subdomain_scanner

# Get latest scan
scan = db.scans.find_one({}, sort=[('created_at', -1)])
if not scan:
    print("❌ No scans found")
    exit(1)

scan_id = scan['_id']
print(f"🔍 Checking scan: {scan_id}\n")

# Get RAW MongoDB data
print("="*70)
print("📊 RAW MongoDB FIELD:")
print("="*70)

sub_raw = db.subdomain_results.find_one(
    {"scan_id": scan_id, "subdomain": "se2001.ds.study.iitm.ac.in"}
)

if sub_raw:
    print("\n✅ Top-level fields:")
    print(f"   risk_score: {sub_raw.get('risk_score')}")
    print(f"   risk_summary: {sub_raw.get('risk_summary', 'MISSING')[:50]}")
    print(f"   identified_risks (top-level): {sub_raw.get('identified_risks', 'MISSING')}")
    print(f"   recommended_fixes (top-level): {sub_raw.get('recommended_fixes', 'MISSING')}")
    
    print("\n✅ Nested risk_analysis object:")
    if sub_raw.get('risk_analysis'):
        risk_obj = sub_raw['risk_analysis']
        print(f"   EXISTS: {type(risk_obj)}")
        print(f"   Keys: {list(risk_obj.keys())}")
        print(f"   risk_analysis.summary: {risk_obj.get('summary', 'MISSING')[:50] if risk_obj.get('summary') else 'MISSING'}")
        print(f"   risk_analysis.identified_risks: {type(risk_obj.get('identified_risks'))}")
        print(f"   risk_analysis.recommended_fixes: {type(risk_obj.get('recommended_fixes'))}")
    else:
        print(f"   MISSING!")

print("\n" + "="*70)
print("What the component expects to find:")
print("="*70)
print("""
subdomain.risk_analysis = {
  'identified_risks': [...],
  'recommended_fixes': [...],
  'risk_score': 65,
  'summary': '...'
}
""")
