#!/usr/bin/env python
import requests
import json

# Test the API endpoint
scan_id = '2687b1e8-fcb3-4437-93d2-9d9c2cc0cc8f'
url = f'http://flask-backend:5000/api/scans/hexstrike/{scan_id}'

response = requests.get(url, headers={'Authorization': 'Bearer dummy'})
print(f'Status: {response.status_code}')

if response.ok:
    data = response.json()
    print(f'\n✅ API Response:')
    print(f'  risk_analysis_completed: {data.get("risk_analysis_completed", "NOT SET")}')
    print(f'  risk_analysis_completed_at: {data.get("risk_analysis_completed_at", "NOT SET")}')
    print(f'  risk_analysis_count: {data.get("risk_analysis_count", "NOT SET")}')
    print(f'  status: {data.get("status", "NOT SET")}')
else:
    print(f'Error: {response.text}')
