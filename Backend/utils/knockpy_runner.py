
# import ssl, socket, datetime, requests, json, subprocess
# from knock import KNOCKPY

# def log(message, level="info"):
#     return json.dumps({
#         "type": "log",
#         "message": message,
#         "level": level,
#         "timestamp": datetime.datetime.utcnow().isoformat()
#     })

# def run_whatweb_scan(domain):
#     try:
#         whatweb_script = r"C:\Users\rahul\WhatWeb-master\whatweb"
#         result = subprocess.run(
#             ["ruby", r"C:\Users\rahul\WhatWeb-master\whatweb", "--log-json=-", domain],
#             stdout=subprocess.PIPE,
#             stderr=subprocess.PIPE,
#             check=True
#         )
#         output = result.stdout.decode("utf-8").strip()
#         lines = output.splitlines()

#         # Try each line until valid JSON is found
#         for line in lines:
#             line = line.strip()
#             if not line:
#                 continue
#             try:
#                 data = json.loads(line)
#                 return data
#             except json.JSONDecodeError:
#                 continue

#         return {"error": "No valid JSON output from WhatWeb"}

#     except subprocess.CalledProcessError as e:
#         return {"error": f"WhatWeb error: {e.stderr.decode('utf-8')}"}
#     except Exception as e:
#         return {"error": f"Exception: {str(e)}"}


# def get_full_certificate(domain):
#     try:
#         context = ssl.create_default_context()
#         with socket.create_connection((domain, 443), timeout=3) as sock:
#             with context.wrap_socket(sock, server_hostname=domain) as ssock:
#                 cert = ssock.getpeercert()
#                 return {
#                     "subject_common_name": next((t[0][1] for t in cert["subject"] if t[0][0] == "commonName"), None),
#                     "issuer_common_name": next((t[0][1] for t in cert["issuer"] if t[0][0] == "commonName"), None),
#                     "valid_from": cert.get("notBefore"),
#                     "valid_to": cert.get("notAfter"),
#                     "serial_number": cert.get("serialNumber", None),
#                     "full_raw": cert
#                 }
#     except Exception as e:
#         return {"error": str(e)}

# def get_mxtoolbox_data(domain, api_key):
#     try:
#         url = f"https://api.mxtoolbox.com/api/v1/lookup/dns/{domain}?authorization={api_key}"
#         response = requests.get(url)
#         if response.status_code == 200:
#             return response.json()
#         else:
#             return {"error": True, "status": response.status_code, "message": response.text}
#     except Exception as e:
#         return {"error": True, "message": str(e)}

# def get_dnsdumpster_data(domain, api_key):
#     try:
#         url = f"https://api.dnsdumpster.com/domain/{domain}"
#         headers = {"X-API-Key": api_key}
#         response = requests.get(url, headers=headers)
#         if response.status_code == 200:
#             return response.json()
#         else:
#             return {"error": True, "status": response.status_code, "message": response.text}
#     except Exception as e:
#         return {"error": True, "message": str(e)}

# def run_knockpy_and_enhance_streaming(domain, collection, mxtoolbox_api_key, dnsdumpster_api_key):
#     yield log(f"Starting Knockpy scan on: {domain}", level="info")
#     print(f"🚀 Starting Knockpy scan on: {domain}")

#     try:
#         results = KNOCKPY(domain, recon=True, bruteforce=True)
#     except Exception as e:
#         yield log(f"❌ Knockpy failed: {str(e)}", level="error")
#         print(f"❌ Knockpy failed: {str(e)}")
#         return

#     yield log(f"✅ Knockpy completed. {len(results)} subdomains found.", level="info")
#     print(f"✅ Knockpy completed. {len(results)} subdomains found.")

#     try:
#         collection.delete_many({})
#         yield log("🗑️ Cleared existing subdomain records in DB", level="warn")
#         print("🗑️ Cleared existing subdomain records in DB")
#     except Exception as clear_err:
#         err_msg = f"❌ Failed to clear old records: {str(clear_err)}"
#         yield log(err_msg, level="error")
#         print(err_msg)
#         return

#     for idx, entry in enumerate(results):
#         try:
#             subdomain = entry.get("domain")
#             message = f"[{idx+1}/{len(results)}] ▶️ Processing: {subdomain}"
#             print(message)
#             yield log(message, level="info")

#             # ✅ SSL Cert
#             cert_data = get_full_certificate(subdomain)
#             if "error" in cert_data:
#                 warning = f"⚠️ SSL Fetch Failed: {cert_data['error']}"
#                 print(f"   {warning}")
#                 yield log(warning, level="warn")
#             else:
#                 cert_msg = f"🔐 SSL Cert: CN={cert_data.get('subject_common_name')}"
#                 print(f"   {cert_msg}")
#                 yield log(cert_msg, level="info")

#             # ✅ MXToolbox
#             mxtoolbox_data = get_mxtoolbox_data(subdomain, mxtoolbox_api_key)
#             if mxtoolbox_data.get("error"):
#                 warning = f"⚠️ MXToolbox Failed: {mxtoolbox_data.get('message')}"
#                 print(f"   {warning}")
#                 yield log(warning, level="warn")
#             else:
#                 success_msg = f"📡 MXToolbox Lookup Success"
#                 print(f"   {success_msg}")
#                 yield log(success_msg, level="info")

#             # ✅ DNSDumpster
#             dnsdumpster_data = get_dnsdumpster_data(subdomain, dnsdumpster_api_key)
#             if dnsdumpster_data.get("error"):
#                 warning = f"⚠️ DNSDumpster Failed: {dnsdumpster_data.get('message')}"
#                 print(f"   {warning}")
#                 yield log(warning, level="warn")
#             else:
#                 success_msg = f"🔎 DNSDumpster Lookup Success"
#                 print(f"   {success_msg}")
#                 yield log(success_msg, level="info")

#             # ✅ WhatWeb
#             whatweb_data = run_whatweb_scan(subdomain)
#             if whatweb_data.get("error"):
#                 warning = f"⚠️ WhatWeb Failed: {whatweb_data['error']}"
#                 print(f"   {warning}")
#                 yield log(warning, level="warn")
#             else:
#                 success_msg = f"🕵️ WhatWeb Fingerprint Success"
#                 print(f"   {success_msg}")
#                 yield log(success_msg, level="info")

#             # ✅ Save all to entry
#             entry["cert_details"] = cert_data
#             entry["mxtoolbox"] = mxtoolbox_data
#             entry["dnsdumpster"] = dnsdumpster_data
#             entry["whatweb"] = whatweb_data
#             entry["scanned_at"] = datetime.datetime.utcnow().isoformat()

#             # ✅ Store in MongoDB
#             res = collection.update_one({"domain": subdomain}, {"$set": entry}, upsert=True)
#             if res.acknowledged:
#                 mongo_msg = f"✅ MongoDB Updated: {subdomain}"
#                 print(f"   {mongo_msg}")
#                 yield log(mongo_msg, level="success")
#             else:
#                 warn_msg = f"⚠️ MongoDB update not acknowledged for: {subdomain}"
#                 print(f"   {warn_msg}")
#                 yield log(warn_msg, level="warn")

#             # ✅ Yield raw JSON too
#             yield json.dumps(entry)

#         except Exception as entry_err:
#             error_msg = f"❌ Error processing {entry.get('domain', 'unknown')}: {str(entry_err)}"
#             print(f"   {error_msg}")
#             yield log(error_msg, level="error")
#             continue

#     print("🏁 Scan & enrichment complete.")
#     yield log("🏁 Scan & enrichment complete.", level="success")
import ssl, socket, datetime, requests, json, subprocess, time, os, uuid
from knock import KNOCKPY
from zapv2 import ZAPv2
import pytz

# IST timezone
IST = pytz.timezone('Asia/Kolkata')

def log(message, level="info"):
    return json.dumps({
        "type": "log",
        "message": message,
        "level": level,
        "timestamp": datetime.datetime.utcnow().isoformat()
    })

def result(data):
    return json.dumps({"type": "result", "data": data})

def run_dnsx(subdomain):
    """Run DNSx to get DNS records (A records, hosts, etc.)"""
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        tools_dir = os.path.normpath(os.path.join(base_dir, '..', 'tools'))
        
        is_windows = os.name == "nt"
        dnsx = os.path.join(tools_dir, "dnsx.exe") if is_windows else os.path.join(tools_dir, "dnsx")
        
        if not os.path.exists(dnsx):
            return {"error": "DNSx not found"}
        
        result = subprocess.run(
            [dnsx, "-silent", "-json"],
            input=subdomain,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=False,
            timeout=10
        )
        
        if result.returncode != 0 or not result.stdout.strip():
            return {"error": "DNSx failed or no result"}

        records = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue

        if not records:
            return {"error": "DNSx returned empty or invalid NDJSON"}

        merged: dict[str, object] = {"a": [], "host": None}
        for rec in records:
            if isinstance(rec, dict):
                if rec.get("a"):
                    if isinstance(rec["a"], list):
                        merged["a"].extend(rec["a"])
                    else:
                        merged["a"].append(rec["a"])
                if rec.get("host") and not merged.get("host"):
                    merged["host"] = rec.get("host")

        merged["a"] = list({str(x) for x in merged.get("a", []) if x})  # unique, stringified

        return merged
    except subprocess.TimeoutExpired:
        return {"error": "DNSx timeout"}
    except Exception as e:
        return {"error": str(e)}

def run_httpx(subdomain):
    """Run HTTPx to get HTTP status, headers, TLS info, technology, etc."""
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        tools_dir = os.path.normpath(os.path.join(base_dir, '..', 'tools'))
        
        is_windows = os.name == "nt"
        httpx = os.path.join(tools_dir, "httpx.exe") if is_windows else os.path.join(tools_dir, "httpx")
        
        if not os.path.exists(httpx):
            return {"error": "HTTPx not found"}
        
        result = subprocess.run(
            [httpx, "-silent", "-json", "-tls-probe", "-title", "-status-code", "-tech-detect"],
            input=f"{subdomain}\n".encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=False,
            shell=False,
            timeout=30
        )
        
        if result.returncode != 0 or not result.stdout:
            return {"error": "HTTPx failed or no result"}

        decoded = result.stdout.decode(errors='ignore').strip()
        if not decoded:
            return {"error": "HTTPx returned empty output"}

        records = []
        for line in decoded.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue

        if not records:
            return {"error": "Invalid NDJSON from HTTPx"}

        rec0 = records[0] if isinstance(records[0], dict) else {}

        return {
            "status_code": rec0.get("status_code"),
            "title": rec0.get("title"),
            "url": rec0.get("url"),
            "tech": rec0.get("tech") or rec0.get("technologies"),
            "webserver": rec0.get("webserver"),
            "tls": rec0.get("tls"),
            "raw": rec0
        }
    except subprocess.TimeoutExpired:
        return {"error": "HTTPx timeout"}
    except Exception as e:
        return {"error": str(e)}

def run_whatweb_scan(domain):
    try:
        # Use system whatweb binary (works in Linux Docker and Windows with WSL)
        result = subprocess.run(
            ["whatweb", "--log-json=-", domain],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,  # Don't raise error on non-zero exit
            timeout=30
        )
        
        if result.returncode != 0:
            # WhatWeb failed but that's ok, return graceful error
            stderr_msg = result.stderr.decode('utf-8', errors='ignore').strip()
            return {"error": f"WhatWeb unavailable: {stderr_msg[:100]}", "status": "skipped"}
        
        output = result.stdout.decode("utf-8").strip()
        if not output:
            return {"error": "No output from WhatWeb", "status": "skipped"}
        
        lines = output.splitlines()
        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                return data
            except json.JSONDecodeError:
                continue
        
        # If we got here, no valid JSON found but no error either
        return {"status": "no_data", "raw_output": output[:500]}
    
    except subprocess.TimeoutExpired:
        return {"error": "WhatWeb timeout (>30s)", "status": "timeout"}
    except FileNotFoundError:
        return {"error": "WhatWeb binary not found", "status": "not_installed"}
    except Exception as e:
        return {"error": f"WhatWeb exception: {str(e)[:100]}", "status": "error"}

def get_full_certificate(domain):
    try:
        context = ssl.create_default_context()
        with socket.create_connection((domain, 443), timeout=3) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as ssock:
                cert = ssock.getpeercert()
                return {
                    "subject_common_name": next((t[0][1] for t in cert["subject"] if t[0][0] == "commonName"), None),
                    "issuer_common_name": next((t[0][1] for t in cert["issuer"] if t[0][0] == "commonName"), None),
                    "valid_from": cert.get("notBefore"),
                    "valid_to": cert.get("notAfter"),
                    "serial_number": cert.get("serialNumber", None),
                    "full_raw": cert
                }
    except Exception as e:
        return {"error": str(e)}

def get_mxtoolbox_data(domain, api_key):
    try:
        url = f"https://api.mxtoolbox.com/api/v1/lookup/dns/{domain}?authorization={api_key}"
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            
            # Parse and clean the MXToolbox response
            parsed_data = {
                "TimeRecorded": data.get("TimeRecorded"),
                "TimeToComplete": data.get("TimeToComplete"),
                "ReportingNameServer": data.get("ReportingNameServer"),
                "Warnings": data.get("Warnings", []),  # Actual warnings (usually empty if no issues)
                "Failed": data.get("Failed", []),  # Actual failures/errors
                "Passed": data.get("Passed", []),  # Tests that passed
                "Information": data.get("Information", []),  # DNS record information
                "Transcript": data.get("Transcript", []),  # DNS lookup transcript
                "RelatedLookups": [
                    {"Name": lookup.get("Name"), "Url": lookup.get("URL")}
                    for lookup in data.get("RelatedLookups", [])
                ],
                # Note: 'Timeouts' in MXToolbox API are test definitions, not actual timeout events
                # Only include if there are actual timeout-related issues in Failed/Warnings
                "ActualTimeouts": [
                    item for item in (data.get("Failed", []) + data.get("Warnings", []))
                    if "timeout" in item.get("Name", "").lower() or "responding" in item.get("Name", "").lower()
                ]
            }
            
            return parsed_data
        else:
            return {"error": True, "status": response.status_code, "message": response.text}
    except Exception as e:
        return {"error": True, "message": str(e)}

def get_dnsdumpster_data(domain, api_key):
    try:
        url = f"https://api.dnsdumpster.com/domain/{domain}"
        headers = {"X-API-Key": api_key}
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": True, "status": response.status_code, "message": response.text}
    except Exception as e:
        return {"error": True, "message": str(e)}

def run_knockpy_and_enhance_streaming(domain, collection, mxtoolbox_api_key, dnsdumpster_api_key, scan_id=None):
    import uuid
    if not scan_id:
        scan_id = str(uuid.uuid4())
    
    yield log(f"Starting Knockpy scan on: {domain} [scan_id: {scan_id}]", level="info")
    print(f"🚀 Starting Knockpy scan on: {domain} [scan_id: {scan_id}]")

    # Run Knockpy with retry logic for rate-limited external APIs
    # Knockpy with bruteforce=False only returns the base domain, not subdomains
    # So we NEED bruteforce=True to find subdomains, but that hits rate limits
    # Solution: Implement retry with exponential backoff
    from concurrent.futures import ThreadPoolExecutor, TimeoutError
    
    results = None
    max_retries = 3
    retry_count = 0
    base_wait = 5  # Start with 5s backoff
    
    while retry_count < max_retries and results is None:
        if retry_count > 0:
            wait_time = base_wait * (2 ** (retry_count - 1))  # Exponential backoff: 5s, 10s, 20s
            msg = f"🔄 Retry {retry_count}/{max_retries-1}: Waiting {wait_time}s before retry..."
            print(msg)
            yield log(msg, level="info")
            time.sleep(wait_time)
        
        with ThreadPoolExecutor(max_workers=1) as executor:
            # Enable bruteforce=True to find subdomains, but with timeout to avoid hanging
            # Use dns=8.8.8.8 to ensure we're using public DNS (not local which might have access issues)
            future = executor.submit(
                KNOCKPY, 
                domain,
                bruteforce=True,        # NEED this to find subdomains
                recon=False,            # Don't do full external recon (AlienVault, etc.)
                silent=True,            # Minimize logging
                threads=20,             # Parallel DNS lookups
                timeout=10,             # Individual query timeout
                dns='8.8.8.8'           # Use Google DNS explicitly
            )
            start_wait = time.time()
            last_heartbeat = start_wait
            max_wait = 120  # 2 minutes per attempt

            # Heartbeat while Knockpy runs
            while not future.done():
                elapsed = time.time() - start_wait
                if elapsed > max_wait:
                    future.cancel()
                    msg = f"⏱️ Knockpy attempt {retry_count+1} exceeded {max_wait}s; retrying..."
                    yield log(msg, level="warn")
                    print(msg)
                    results = None
                    break
                
                # Only log heartbeat every 15s
                now = time.time()
                if now - last_heartbeat > 15:
                    yield log(f"⏳ Knockpy running... ({int(elapsed)}s elapsed)", level="info")
                    last_heartbeat = now
                
                time.sleep(2)

            # Try to get results if future completed
            if future.done() and results is None:
                try:
                    results = future.result()
                except TimeoutError:
                    msg = f"⏱️ Knockpy attempt {retry_count+1} timed out; retrying..."
                    yield log(msg, level="warn")
                    print(msg)
                    results = None
                except Exception as e:
                    # Check if it's a rate-limit error
                    err_str = str(e).lower()
                    if '429' in err_str or 'too many requests' in err_str or '503' in err_str:
                        msg = f"⚠️ Rate-limited (attempt {retry_count+1}); will retry with backoff..."
                        yield log(msg, level="warn")
                        print(msg)
                        results = None
                    else:
                        msg = f"❌ Knockpy error: {str(e)[:150]}"
                        yield log(msg, level="warn")
                        print(msg)
                        results = None
        
        retry_count += 1

    # If still no results, return base domain only (no fake subdomain testing)
    if not results or (isinstance(results, dict) and results.get('domain') == domain and len([k for k in results.keys() if results.get(k)]) == 1):
        msg = f"⚠️ Knockpy found no subdomains; returning base domain: {domain}"
        yield log(msg, level="warn")
        print(msg)
        # Only return the actual base domain that was scanned, don't create fake subdomains
        results = [{"domain": domain, "ip": []}]

    # Normalize results to always be a list
    if isinstance(results, dict):
        # Knockpy returns a single dict for the base domain when bruteforce=False
        # Convert to list format for consistency
        results = [results]
    elif not isinstance(results, (list, tuple)):
        try:
            results = list(results)
        except Exception:
            msg = "⚠️ Results not iterable; using base domain only"
            yield log(msg, level="error")
            print(msg)
            results = [{"domain": domain}]
    
    # Filter out empty results
    results = [r for r in results if r and r.get("domain")]
    
    if not results:
        msg = "⚠️ No subdomains found by Knockpy"
        yield log(msg, level="warn")
        print(msg)
        return

    yield log(f"✅ Knockpy completed. {len(results)} subdomains found.", level="info")
    print(f"✅ Knockpy completed. {len(results)} subdomains found.")

    try:
        collection.delete_many({})
        yield log("🗑️ Cleared existing subdomain records in DB", level="warn")
        print("🗑️ Cleared existing subdomain records in DB")
    except Exception as clear_err:
        err_msg = f"❌ Failed to clear old records: {str(clear_err)}"
        yield log(err_msg, level="error")
        print(err_msg)
        return

    # ✅ First: Save raw Knockpy results immediately (don't wait for enrichment)
    # This ensures we have the base data even if enrichment fails
    msg = f"💾 Saving raw Knockpy results to MongoDB ({len(results)} subdomains)..."
    print(msg)
    yield log(msg, level="info")
    
    saved_count = 0
    for idx, entry in enumerate(results):
        try:
            subdomain = entry.get("domain")
            if not subdomain:
                continue
            
            # Ensure subdomain field for frontend compatibility
            if not entry.get("subdomain"):
                entry["subdomain"] = subdomain
            
            # Add scan metadata
            entry["scan_id"] = scan_id
            entry["scanned_at"] = datetime.datetime.now(IST).isoformat()
            
            # Store in MongoDB
            res = collection.update_one({"domain": subdomain}, {"$set": entry}, upsert=True)
            if res.acknowledged:
                saved_count += 1
        except Exception as e:
            yield log(f"⚠️ Failed to save {entry.get('domain', 'unknown')}: {str(e)[:100]}", level="warn")
            continue
    
    msg = f"✅ Saved {saved_count}/{len(results)} subdomains to MongoDB"
    print(msg)
    yield log(msg, level="info")

    # ✅ Setup ZAP once (optional integration - gracefully skip if unavailable)
    import os
    ZAP_ENABLED = os.getenv('ZAP_ENABLED', 'false').lower() == 'true'
    
    zap = None
    if ZAP_ENABLED:
        # Try multiple addresses: localhost (local dev), host.docker.internal (Docker), zap (Docker service), 127.0.0.1
        zap_addresses = [os.getenv('ZAP_ADDRESS', 'localhost'), 'host.docker.internal', 'zap', '127.0.0.1']
        ZAP_PORT = os.getenv('ZAP_PORT', '8080')
        ZAP_API_KEY = os.getenv('ZAP_API_KEY', '')
        
        zap_connected = False
        for attempt_addr in zap_addresses:
            try:
                zap = ZAPv2(apikey=ZAP_API_KEY, proxies={
                    'http': f'http://{attempt_addr}:{ZAP_PORT}',
                    'https': f'http://{attempt_addr}:{ZAP_PORT}'
                })
                zap_version = zap.core.version
                print(f"✅ Connected to ZAP at {attempt_addr}:{ZAP_PORT} | Version: {zap_version}")
                yield log(f"✅ Connected to ZAP at {attempt_addr}:{ZAP_PORT} | Version: {zap_version}", level="info")
                zap_connected = True
                break
            except Exception as zap_err:
                print(f"⚠️  Cannot reach ZAP at {attempt_addr}:{ZAP_PORT}: {str(zap_err)[:100]}")
                continue
        
        if not zap_connected:
            zap = None
            error_msg = f"❌ ZAP connection failed on all addresses. Please ensure ZAP is running on localhost:8080"
            print(error_msg)
            yield log(error_msg, level="error")
    else:
        print("⚠️  ZAP_ENABLED=false in .env - skipping vulnerability scanning")
        yield log(f"⚠️  ZAP is disabled in .env - skipping active vulnerability scanning", level="warn")

    # ✅ SECOND: Enrich results with DNSx/HTTPx/MXToolbox/DNSDumpster (background task, doesn't block initial save)
    msg = f"🔄 Starting enrichment of {len(results)} subdomains with DNSx/HTTPx/SSL/MXToolbox/DNSDumpster/WhatWeb..."
    print(msg)
    yield log(msg, level="info")
    
    enriched_count = 0
    for idx, entry in enumerate(results):
        try:
            subdomain = entry.get("domain")
            message = f"[{idx+1}/{len(results)}] ▶️ Enriching: {subdomain}"
            print(message)
            yield log(message, level="info")
            
            # ✅ Record scan start time
            scan_start = datetime.datetime.now(IST)
            
            # ✅ 0. Ensure subdomain field exists for frontend compatibility
            # Knockpy stores in "domain", Subfinder stores in "subdomain"
            if not entry.get("subdomain"):
                entry["subdomain"] = subdomain

            # ✅ 1. Run DNSx to get DNS records (A records, IPs, etc.)
            dnsx_msg = f"🌐 Running DNSx for: {subdomain}"
            print(f"   {dnsx_msg}")
            yield log(dnsx_msg, level="info")
            dnsx_data = run_dnsx(subdomain)
            if "error" in dnsx_data:
                warn_msg = f"⚠️ DNSx failed: {dnsx_data['error']}"
                print(f"   {warn_msg}")
                yield log(warn_msg, level="warn")
                dnsx_data = {}
            else:
                success_msg = f"✅ DNSx retrieved A records for: {subdomain}"
                print(f"   {success_msg}")
                yield log(success_msg, level="info")
            
            # Add dnsx fields with httpx_ prefix to match subfinder format
            for k, v in dnsx_data.items():
                entry[f"dnsx_{k}"] = v

            # ✅ 2. Run HTTPx to get HTTP status, TLS info, technology detection
            httpx_msg = f"🕸️ Running HTTPx for: {subdomain}"
            print(f"   {httpx_msg}")
            yield log(httpx_msg, level="info")
            httpx_data = run_httpx(subdomain)
            if "error" in httpx_data:
                warn_msg = f"⚠️ HTTPx failed: {httpx_data['error']}"
                print(f"   {warn_msg}")
                yield log(warn_msg, level="warn")
            else:
                success_msg = f"✅ HTTPx retrieved status, TLS, and tech for: {subdomain}"
                print(f"   {success_msg}")
                yield log(success_msg, level="info")
                
                # Map HTTPx fields to standardized format (matching subfinder output)
                for k, v in httpx_data.items():
                    if k == "tls" and isinstance(v, dict):
                        # Flatten TLS fields and extract version
                        for subk, subv in v.items():
                            entry[f"httpx_tls_{subk}"] = subv
                        # Store TLS version separately for easy access
                        if "version" in v:
                            entry["tls_version"] = v["version"]
                        # Also check cipher for version info (e.g., TLS_AES_128_GCM_SHA256 = TLS 1.3)
                        elif "cipher" in v:
                            cipher = v["cipher"]
                            if "TLS_" in cipher and "_SHA256" in cipher:
                                entry["tls_version"] = "TLS 1.3"
                            elif cipher.startswith("TLS_"):
                                entry["tls_version"] = "TLS 1.2"
                    elif k != "tls":
                        entry[f"httpx_{k}"] = v

            # ✅ 3. SSL Certificate details (backup if HTTPx didn't get them)
            if "httpx_tls_issuer_cn" not in entry:
                try:
                    cert_data = get_full_certificate(subdomain)
                    if "error" not in cert_data:
                        entry["cert_details"] = cert_data
                        cert_msg = f"🔐 SSL Cert: CN={cert_data.get('subject_common_name')}"
                        print(f"   {cert_msg}")
                        yield log(cert_msg, level="info")
                except Exception as ssl_err:
                    yield log(f"⚠️ SSL Error: {str(ssl_err)}", level="warn")

            # ✅ 4. MXToolbox DNS Lookup (provides comprehensive DNS details)
            if mxtoolbox_api_key:
                mxtoolbox_msg = f"📡 Running MXToolbox DNS lookup for: {subdomain}"
                print(f"   {mxtoolbox_msg}")
                yield log(mxtoolbox_msg, level="info")
                mxtoolbox_data = get_mxtoolbox_data(subdomain, mxtoolbox_api_key)
                if mxtoolbox_data.get("error"):
                    warning = f"⚠️ MXToolbox Failed: {mxtoolbox_data.get('message', 'Unknown error')}"
                    print(f"   {warning}")
                    yield log(warning, level="warn")
                else:
                    entry["mxtoolbox"] = mxtoolbox_data
                    success_msg = f"✅ MXToolbox DNS Lookup Success"
                    print(f"   {success_msg}")
                    yield log(success_msg, level="info")
            else:
                yield log("⚠️ MXToolbox API key not provided, skipping DNS lookup", level="warn")

            # ✅ 5. DNSDumpster Lookup (additional DNS reconnaissance)
            if dnsdumpster_api_key:
                dnsdumpster_msg = f"🔎 Running DNSDumpster lookup for: {subdomain}"
                print(f"   {dnsdumpster_msg}")
                yield log(dnsdumpster_msg, level="info")
                dnsdumpster_data = get_dnsdumpster_data(subdomain, dnsdumpster_api_key)
                if dnsdumpster_data.get("error"):
                    warning = f"⚠️ DNSDumpster Failed: {dnsdumpster_data.get('message', 'Unknown error')}"
                    print(f"   {warning}")
                    yield log(warning, level="warn")
                else:
                    entry["dnsdumpster"] = dnsdumpster_data
                    success_msg = f"✅ DNSDumpster Lookup Success"
                    print(f"   {success_msg}")
                    yield log(success_msg, level="info")
            else:
                yield log("⚠️ DNSDumpster API key not provided, skipping lookup", level="warn")

            # ✅ 6. WhatWeb Technology Fingerprinting
            whatweb_msg = f"🕵️ Running WhatWeb fingerprint for: {subdomain}"
            print(f"   {whatweb_msg}")
            yield log(whatweb_msg, level="info")
            whatweb_data = run_whatweb_scan(subdomain)
            if whatweb_data.get("error"):
                warning = f"⚠️ WhatWeb Failed: {whatweb_data['error']}"
                print(f"   {warning}")
                yield log(warning, level="warn")
            else:
                entry["whatweb"] = whatweb_data
                success_msg = f"✅ WhatWeb Fingerprint Success"
                print(f"   {success_msg}")
                yield log(success_msg, level="info")

            # ✅ 7. Nmap Port Scanning
            from nmap import run_single_nmap_scan
            nmap_msg = f"🔍 Running Nmap port scan for: {subdomain}"
            print(f"   {nmap_msg}")
            yield log(nmap_msg, level="info")
            nmap_data = run_single_nmap_scan(subdomain)
            if nmap_data.get("error"):
                warning = f"⚠️ Nmap Failed: {nmap_data['error']}"
                print(f"   {warning}")
                yield log(warning, level="warn")
            else:
                entry["nmap"] = nmap_data
                # Extract open ports to top-level for easy access
                entry["open_ports"] = nmap_data.get("open_ports", [])
                ports_found = len(entry["open_ports"])
                success_msg = f"✅ Nmap found {ports_found} open ports"
                print(f"   {success_msg}")
                yield log(success_msg, level="info")

            # ✅ 8. ZAP Security Scanning (only if ZAP is available)
            if zap:
                from zap import run_single_zap_scan
                zap_msg = f"🔐 Running ZAP security scan for: {subdomain}"
                print(f"   {zap_msg}")
                yield log(zap_msg, level="info")
                zap_data = run_single_zap_scan(subdomain)
                if zap_data.get("error"):
                    warning = f"⚠️ ZAP Scan Failed: {zap_data['error']}"
                    print(f"   {warning}")
                    yield log(warning, level="warn")
                else:
                    entry["zap"] = zap_data
                    alerts_count = len(zap_data.get("alerts", []))
                    if alerts_count > 0:
                        success_msg = f"⚠️ ZAP found {alerts_count} security alerts"
                        print(f"   {success_msg}")
                        yield log(success_msg, level="warn")
                    else:
                        success_msg = f"✅ ZAP scan complete - No vulnerabilities found"
                        print(f"   {success_msg}")
                        yield log(success_msg, level="info")
            else:
                yield log("⚠️ ZAP not available, skipping security scan", level="warn")

            # ✅ 9. Calculate scan duration
            scan_end = datetime.datetime.now(IST)
            scan_duration_ms = int((scan_end - scan_start).total_seconds() * 1000)
            entry["scan_duration_ms"] = scan_duration_ms
            entry["scan_start_time"] = scan_start.isoformat()
            entry["scan_end_time"] = scan_end.isoformat()

            # Normalize/flatten important fields for frontend compatibility
            # Ensure nmap open_ports exists at both nmap.open_ports and top-level open_ports
            if isinstance(entry.get("nmap"), dict):
                entry["nmap"]["open_ports"] = entry["nmap"].get("open_ports", entry.get("open_ports", []))
                entry["open_ports"] = entry.get("open_ports", entry["nmap"].get("open_ports", []))

            # Ensure ZAP alerts are available at a top-level `zap_alerts` key
            if isinstance(entry.get("zap"), dict):
                entry["zap_alerts"] = entry["zap"].get("alerts", [])
            elif entry.get("zap") and isinstance(entry.get("zap"), list):
                entry["zap_alerts"] = entry.get("zap")
            else:
                entry["zap_alerts"] = entry.get("zap_alerts", [])

            # Ensure tls_version is set (try multiple fallbacks)
            if not entry.get("tls_version"):
                if entry.get("httpx_tls_version"):
                    entry["tls_version"] = entry.get("httpx_tls_version")
                elif entry.get("httpx_tls_cipher"):
                    cipher = entry.get("httpx_tls_cipher")
                    if isinstance(cipher, str):
                        if "TLS_" in cipher and "_SHA256" in cipher:
                            entry["tls_version"] = "TLS 1.3"
                        elif cipher.startswith("TLS_"):
                            entry["tls_version"] = "TLS 1.2"
                elif entry.get("cert_details") and isinstance(entry["cert_details"], dict):
                    raw = entry["cert_details"].get("full_raw")
                    if isinstance(raw, dict):
                        ver = raw.get("version")
                        if ver:
                            entry["tls_version"] = f"TLS {ver}"

            # ✅ 8. Add scan metadata
            entry["scan_id"] = scan_id
            entry["scanned_at"] = datetime.datetime.now(IST).isoformat()
            
            # Store in MongoDB with enriched data
            try:
                res = collection.update_one({"domain": subdomain}, {"$set": entry}, upsert=True)
                if res.acknowledged:
                    enriched_count += 1
                    mongo_msg = f"✅ MongoDB Updated: {subdomain}"
                    print(f"   {mongo_msg}")
                    yield log(mongo_msg, level="success")
                else:
                    warn_msg = f"⚠️ MongoDB update not acknowledged for: {subdomain}"
                    print(f"   {warn_msg}")
                    yield log(warn_msg, level="warn")
            except Exception as db_err:
                yield log(f"❌ MongoDB error: {str(db_err)}", level="error")

            # ✅ Yield the complete enriched entry as JSON
            try:
                yield json.dumps(entry)
            except Exception as json_err:
                yield log(f"⚠️ Could not serialize entry: {str(json_err)}", level="warn")

        except Exception as entry_err:
            error_msg = f"❌ Error processing {entry.get('domain', 'unknown')}: {str(entry_err)}"
            print(f"   {error_msg}")
            yield log(error_msg, level="error")
            # Continue instead of crashing

    msg = f"✅ Enrichment complete: {enriched_count}/{len(results)} subdomains enriched"
    print("🏁 " + msg)
    yield log("🏁 " + msg, level="success")