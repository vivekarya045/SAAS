# Updated scanner_task_runner.py - Uses comprehensive scanner for automated scans

import os
import uuid
import json
from datetime import datetime
import pytz
from .comprehensive_scanner import ComprehensiveScanner

india = pytz.timezone("Asia/Kolkata")  # IST timezone


def run_scan_once(domain, collection):
    """
    Run a complete security scan using all tools
    
    Args:
        domain: Target domain to scan
        collection: MongoDB collection to store results
    
    Returns:
        Dict with scan status and results
    """
    # Generate unique scan ID with IST timestamp
    scan_id = datetime.now(india).strftime("%Y%m%d%H%M%S") + "_" + str(uuid.uuid4())
    
    print(f"[AUTO-SCAN] ✅ Starting comprehensive scan")
    print(f"[AUTO-SCAN] 📋 Scan ID: {scan_id}")
    print(f"[AUTO-SCAN] 🎯 Target: {domain}")
    
    try:
        # Initialize scanner (will auto-download tools if needed)
        scanner = ComprehensiveScanner()
        
        # Run subfinder to enumerate subdomains
        print(f"[AUTO-SCAN] 🔍 Step 1/4: Enumerating subdomains...")
        subdomains = scanner.run_subfinder(domain)
        
        if not subdomains:
            print(f"[AUTO-SCAN] ⚠️  No subdomains found for: {domain}")
            return {
                "status": "completed",
                "domain": domain,
                "subdomains_found": 0,
                "subdomains_stored": 0,
                "scan_id": scan_id
            }
        
        print(f"[AUTO-SCAN] ✅ Found {len(subdomains)} subdomains")
        
        # Run DNSx to resolve DNS
        print(f"[AUTO-SCAN] 🌐 Step 2/4: Resolving DNS records...")
        dns_results = scanner.run_dnsx(subdomains)
        dns_lookup = {item['host']: item for item in dns_results}
        print(f"[AUTO-SCAN] ✅ Resolved {len(dns_results)} DNS records")
        
        # Run HTTPx to probe HTTP/HTTPS
        print(f"[AUTO-SCAN] 🌐 Step 3/4: Probing HTTP/HTTPS services...")
        http_results = scanner.run_httpx(subdomains)
        http_lookup = {}
        live_urls = []
        for item in http_results:
            host = item.get('host', item.get('input', ''))
            http_lookup[host] = item
            if item.get('url'):
                live_urls.append(item['url'])
        print(f"[AUTO-SCAN] ✅ Found {len(live_urls)} live services")
        
        # Run Nuclei for vulnerability scanning (only on live URLs)
        vulnerabilities_by_host = {}
        if live_urls:
            print(f"[AUTO-SCAN] 🔍 Step 4/4: Scanning for vulnerabilities...")
            vulnerabilities = scanner.run_nuclei(live_urls)
            
            # Group vulnerabilities by host
            from urllib.parse import urlparse
            for vuln in vulnerabilities:
                host = vuln.get('host', vuln.get('matched-at', ''))
                if host:
                    parsed = urlparse(host)
                    hostname = parsed.netloc or parsed.path
                    if hostname not in vulnerabilities_by_host:
                        vulnerabilities_by_host[hostname] = []
                    vulnerabilities_by_host[hostname].append(vuln)
            
            print(f"[AUTO-SCAN] ✅ Found {len(vulnerabilities)} potential vulnerabilities")
        else:
            print(f"[AUTO-SCAN] ⚠️  No live services found, skipping Nuclei scan")
        
        # Store all results in MongoDB
        print(f"[AUTO-SCAN] 💾 Storing results in database...")
        stored_count = 0
        
        for subdomain in subdomains:
            try:
                # Build comprehensive result document
                result_doc = {
                    "scan_id": scan_id,
                    "domain": domain,
                    "subdomain": subdomain,
                    "scanned_at": datetime.now(india).isoformat(),
                    "found_by": "subfinder"
                }
                
                # Add DNS data
                if subdomain in dns_lookup:
                    dns_data = dns_lookup[subdomain]
                    result_doc.update({f"dnsx_{k}": v for k, v in dns_data.items()})
                
                # Add HTTP data
                if subdomain in http_lookup:
                    http_data = http_lookup[subdomain]
                    result_doc.update({f"httpx_{k}": v for k, v in http_data.items()})
                    
                    # Add SSL certificate if HTTPS
                    if http_data.get('url', '').startswith('https://'):
                        cert_data = scanner.get_ssl_certificate(subdomain)
                        result_doc['ssl_certificate'] = cert_data
                
                # Add vulnerabilities
                if subdomain in vulnerabilities_by_host:
                    result_doc['vulnerabilities'] = vulnerabilities_by_host[subdomain]
                    result_doc['vulnerability_count'] = len(vulnerabilities_by_host[subdomain])
                else:
                    result_doc['vulnerabilities'] = []
                    result_doc['vulnerability_count'] = 0
                
                # Store in MongoDB
                collection.update_one(
                    {"scan_id": scan_id, "subdomain": subdomain},
                    {"$set": result_doc},
                    upsert=True
                )
                
                stored_count += 1
                
            except Exception as e:
                print(f"[AUTO-SCAN] ❌ Error storing {subdomain}: {e}")
                continue
        
        print(f"[AUTO-SCAN] ✅ Done! Stored {stored_count}/{len(subdomains)} results")
        
        return {
            "status": "completed",
            "domain": domain,
            "subdomains_found": len(subdomains),
            "subdomains_stored": stored_count,
            "live_services": len(live_urls),
            "vulnerabilities_found": len(vulnerabilities_by_host),
            "scan_id": scan_id
        }
        
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"[AUTO-SCAN] ❌ Scan failed: {error_detail}")
        return {
            "status": "failed",
            "domain": domain,
            "reason": str(e),
            "error": error_detail,
            "scan_id": scan_id
        }

