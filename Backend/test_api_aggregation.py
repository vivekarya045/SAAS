#!/usr/bin/env python3
"""Simulate API aggregation to see what gets returned"""

from pymongo import MongoClient

client = MongoClient('mongodb://mongo:27017/')
db = client.subdomain_scanner

# Get latest scan
scan = db.scans.find_one({}, sort=[('created_at', -1)])
if not scan:
    print("❌ No scans found")
    exit(1)

scan_id = str(scan['_id'])

# Run same aggregation as API
pipeline = [
    {"$match": {"scan_id": scan_id}},
    {"$sort": {"subdomain": 1, "level": 1}},
    {"$group": {
        "_id": "$subdomain",
        "subdomain": {"$first": "$subdomain"},
        "risk_analysis": {"$last": "$risk_analysis"},
        "risk_score": {"$last": "$risk_score"},
        "risk_summary": {"$last": "$risk_summary"},
        "identified_risks": {"$last": "$identified_risks"},
        "recommended_fixes": {"$last": "$recommended_fixes"},
        "risk_analyzed_at": {"$last": "$risk_analyzed_at"},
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
    }}
]

results = list(db.subdomain_results.aggregate(pipeline))

print("="*70)
print("📤 API RESPONSE (aggregation output):")
print("="*70)

for res in results:
    print(f"\n🔹 {res.get('subdomain')}")
    print(f"   ├─ risk_score: {res.get('risk_score')}")
    print(f"   ├─ risk_analysis (nested): {'✅ EXISTS' if res.get('risk_analysis') else '❌ MISSING'}")
    
    if res.get('risk_analysis'):
        ra = res['risk_analysis']
        print(f"   │  ├─ Keys: {list(ra.keys())}")
        print(f"   │  ├─ summary: {'✅' if ra.get('summary') else '❌'}")
        print(f"   │  ├─ identified_risks: {'✅' if ra.get('identified_risks') else '❌'} ({len(ra.get('identified_risks', []))} items)")
        print(f"   │  └─ recommended_fixes: {'✅' if ra.get('recommended_fixes') else '❌'} ({len(ra.get('recommended_fixes', []))} items)")
    
    print(f"   └─ Top-level identified_risks: {'✅' if res.get('identified_risks') else '❌'}")

print("\n" + "="*70)
