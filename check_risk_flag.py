#!/usr/bin/env python
from pymongo import MongoClient

client = MongoClient('mongodb://mongo-db:27017/')
db = client['subdomain_scanner']

# Get latest scan
scan = db.scans.find_one(sort=[('created_at', -1)])

if scan:
    print('✅ Latest Scan Found:')
    print(f'  ID: {scan["_id"]}')
    print(f'  risk_analysis_completed: {scan.get("risk_analysis_completed", "NOT SET")}')
    print(f'  risk_analysis_count: {scan.get("risk_analysis_count", "NOT SET")}')
    print(f'  subdomain_count: {scan.get("subdomain_count", "NOT SET")}')
    print(f'  status: {scan.get("status", "NOT SET")}')
    print(f'  created_at: {scan.get("created_at", "NOT SET")}')
    
    # Also check if any risk analysis exists in subdomain_results
    results = db.subdomain_results.find_one({'scan_id': str(scan['_id'])})
    if results:
        print(f'\n✅ Subdomain Results Found:')
        print(f'  subdomain: {results.get("subdomain", "NOT SET")}')
        print(f'  risk_score: {results.get("risk_score", "NOT SET")}')
        print(f'  risk_analysis.summary: {"EXISTS" if results.get("risk_analysis", {}).get("summary") else "NOT SET"}')
else:
    print('❌ No scans found')
