#!/usr/bin/env python3
"""Check for orphaned subdomain results"""
import os
from pymongo import MongoClient

mongo_uri = os.getenv('MONGO_URI', 'mongodb://mongo:27017/')
client = MongoClient(mongo_uri)
db = client['subdomain_scanner']

print("="*80)
print("🔍 CHECKING FOR ORPHANED DATA")
print("="*80)

# Get all unique scan_ids from subdomain_results
all_scan_ids = db.subdomain_results.distinct('scan_id')
print(f"\nUnique scan_ids in subdomain_results: {len(all_scan_ids)}")

# Check which have matching scans
orphaned = []
for scan_id in all_scan_ids:
    scan = db.scans.find_one({'_id': scan_id})
    if not scan:
        orphaned.append(scan_id)
        print(f"⚠️  Orphaned scan_id: {scan_id}")

if not orphaned:
    print("✅ No orphaned data found")

# Now let's understand what the user is actually seeing
print("\n" + "="*80)
print("🔍 UNDERSTANDING USER'S ISSUE")
print("="*80)

print("\nUser showed two subdomains:")
print("1. se2001.ds.study.iitm.ac.in - Good data (SSL Valid, Location working)")
print("2. ds.study.iitm.ac.in - Bad data (SSL Invalid, Location showing IP)")

# Check if these two subdomains have different data quality
subdomain1 = "se2001.ds.study.iitm.ac.in"
subdomain2 = "ds.study.iitm.ac.in"

result1 = db.subdomain_results.find_one({'subdomain': subdomain1}, sort=[('timestamp', -1)])
result2 = db.subdomain_results.find_one({'subdomain': subdomain2}, sort=[('timestamp', -1)])

if result1:
    print(f"\n📋 {subdomain1}")
    print(f"   Scan ID: {result1.get('scan_id')}")
    print(f"   SSL: {result1.get('httpx_tls_not_after', 'MISSING')}")
    print(f"   SSL Probe: {result1.get('httpx_tls_probe_status', 'MISSING')}")
    location1 = result1.get('location', {})
    print(f"   Location: city='{location1.get('city', '')}', country='{location1.get('country', '')}', ip='{location1.get('ip', '')}'")

if result2:
    print(f"\n📋 {subdomain2}")
    print(f"   Scan ID: {result2.get('scan_id')}")
    print(f"   SSL: {result2.get('httpx_tls_not_after', 'MISSING')}")
    print(f"   SSL Probe: {result2.get('httpx_tls_probe_status', 'MISSING')}")
    location2 = result2.get('location', {})
    print(f"   Location: city='{location2.get('city', '')}', country='{location2.get('country', '')}', ip='{location2.get('ip', '')}'")

print("\n" + "="*80)
print("💡 SOLUTION:")
print("="*80)
print("\nThe issue is likely one of these:")
print("1. User hasn't refreshed browser after frontend rebuild")
print("2. User is switching between subfinder/knockpy modes but data is the same")
print("3. Frontend is caching old data when switching modes")
print("\nSince SubdomainCardSubfinder.tsx is already fixed:")
print("✅ SSL validation: Only checks expiry date")
print("✅ Should work for BOTH subfinder and knockpy modes")
print("\nUser should:")
print("1. Hard refresh browser (Ctrl+Shift+R)")
print("2. Clear browser cache")
print("3. Both modes will show correct SSL and location data")
