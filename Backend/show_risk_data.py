#!/usr/bin/env python3
from pymongo import MongoClient

client = MongoClient('mongodb://mongo:27017/')
db = client.subdomain_scanner

sub = db.subdomain_results.find_one(
    {'scan_id': '20c53087-0fd3-4192-a494-b3cf316d0ed5', 'subdomain': 'se2001.ds.study.iitm.ac.in'}
)

if sub:
    print('='*60)
    print('🧠 AI RISK ANALYSIS DATA FOR se2001.ds.study.iitm.ac.in')
    print('='*60)
    print(f'\n📊 Risk Score: {sub.get("risk_score")}/100')
    print(f'\n📝 Summary:\n{sub.get("risk_summary", "N/A")}')
    print(f'\n⚠️  Identified Risks ({len(sub.get("identified_risks", []))}):')
    for i, risk in enumerate(sub.get('identified_risks', []), 1):
        print(f'   {i}. {risk}')
    print(f'\n✅ Recommended Fixes ({len(sub.get("recommended_fixes", []))}):')
    for i, fix in enumerate(sub.get('recommended_fixes', []), 1):
        print(f'   {i}. {fix}')
    print(f'\n⏰ Analyzed at: {sub.get("risk_analyzed_at")}')
    print('='*60)
    
    # Also check if risk_analysis nested object exists
    if 'risk_analysis' in sub:
        print('\n✅ HAS risk_analysis object')
        print('   Keys:', list(sub['risk_analysis'].keys()))
    else:
        print('\n⚠️  NO risk_analysis nested object')
        print('   Risk data is stored at top level')
else:
    print('❌ Subdomain not found')
