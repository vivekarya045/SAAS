#!/usr/bin/env python3
"""Test API aggregation pipeline for risk analysis fields"""

from pymongo import MongoClient

client = MongoClient('mongodb://mongo:27017/')
db = client.subdomain_scanner

scan_id = '20c53087-0fd3-4192-a494-b3cf316d0ed5'

# Same aggregation pipeline as API
pipeline = [
    {"$match": {"scan_id": scan_id}},
    {"$sort": {"subdomain": 1, "level": 1}},
    {"$group": {
        "_id": "$subdomain",
        "subdomain": {"$first": "$subdomain"},
        
        # Risk analysis fields
        "risk_analysis": {"$last": "$risk_analysis"},
        "risk_score": {"$last": "$risk_score"},
        "risk_summary": {"$last": "$risk_summary"},
        "identified_risks": {"$last": "$identified_risks"},
        "recommended_fixes": {"$last": "$recommended_fixes"},
        "risk_analyzed_at": {"$last": "$risk_analyzed_at"},
        
        # Basic fields
        "httpx_status_code": {"$last": "$httpx_status_code"},
        "open_ports": {"$last": "$open_ports"},
    }},
    {"$project": {
        "_id": 0,
        "subdomain": 1,
        "risk_analysis": 1,
        "risk_score": 1,
        "risk_summary": 1,
        "identified_risks": 1,
        "recommended_fixes": 1,
        "risk_analyzed_at": 1,
        "httpx_status_code": 1,
        "open_ports": 1,
    }}
]

results = list(db.subdomain_results.aggregate(pipeline))

print("="*60)
print("🧪 API AGGREGATION TEST - RISK ANALYSIS FIELDS")
print("="*60)

for sub in results:
    print(f"\n📍 Subdomain: {sub.get('subdomain')}")
    print(f"   HTTP Status: {sub.get('httpx_status_code')}")
    print(f"   Open Ports: {sub.get('open_ports')}")
    print(f"\n   🧠 RISK DATA:")
    print(f"   ├─ Has risk_analysis object: {'risk_analysis' in sub and sub['risk_analysis'] is not None}")
    print(f"   ├─ Risk Score: {sub.get('risk_score', 'NOT FOUND')}")
    print(f"   ├─ Risk Summary: {sub.get('risk_summary', 'NOT FOUND')[:60] if sub.get('risk_summary') else 'NOT FOUND'}...")
    print(f"   ├─ Identified Risks: {len(sub.get('identified_risks', []))} items")
    print(f"   ├─ Recommended Fixes: {len(sub.get('recommended_fixes', []))} items")
    print(f"   └─ Analyzed At: {sub.get('risk_analyzed_at', 'NOT FOUND')}")

print("\n" + "="*60)
if all(sub.get('risk_score') is not None for sub in results):
    print("✅ SUCCESS: All subdomains have risk data in API response!")
else:
    print("⚠️  WARNING: Some subdomains missing risk data")
print("="*60)
