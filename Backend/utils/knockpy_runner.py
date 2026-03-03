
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

def call_hexstrike_server(subdomain, tools, level, scan_mode="knockpy"):
    """Call HexStrike server to scan subdomain with specific tools for a level"""
    try:
        import requests
        import os
        
        hexstrike_host = os.getenv("HEXSTRIKE_HOST", "hexstrike-server")
        hexstrike_port = os.getenv("HEXSTRIKE_PORT", "8888")
        
        response = requests.post(
            f"http://{hexstrike_host}:{hexstrike_port}/api/scan/subdomain",
            json={"subdomain": subdomain, "mode": scan_mode, "tools": tools},
            timeout=300  # 5 minutes timeout
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": f"HexStrike server returned {response.status_code}: {response.text[:200]}"}
    except requests.exceptions.Timeout:
        return {"error": "HexStrike server timeout (300s)"}
    except requests.exceptions.ConnectionError:
        return {"error": "Cannot connect to HexStrike server"}
    except Exception as e:
        return {"error": f"HexStrike server error: {str(e)[:200]}"}

def run_dnsx(subdomain):
    """Run DNSx to get DNS records (A records, hosts, etc.) + full DNS response"""
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        tools_dir = os.path.normpath(os.path.join(base_dir, '..', 'tools'))
        
        is_windows = os.name == "nt"
        dnsx = os.path.join(tools_dir, "dnsx.exe") if is_windows else os.path.join(tools_dir, "dnsx")
        
        if not os.path.exists(dnsx):
            return {"error": "DNSx not found"}
        
        # ✅ Add -resp flag to get full DNS response (Query ID, Rcode, Opcode, etc.)
        cmd = f"echo {subdomain} | {dnsx} -silent -json -resp"
        print(f"   🔍 dnsx command: echo {subdomain} | dnsx -silent -json -resp")
        
        result = subprocess.run(
            [dnsx, "-silent", "-json", "-resp"],
            input=subdomain,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=False,
            timeout=10
        )
        
        if result.returncode != 0 or not result.stdout.strip():
            print(f"   ❌ dnsx failed or no output")
            return {"error": "DNSx failed or no result"}
        
        print(f"   📊 dnsx stdout length: {len(result.stdout)}")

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
            print(f"   ❌ dnsx returned no valid JSON records")
            return {"error": "DNSx returned empty or invalid NDJSON"}

        merged: dict[str, object] = {"a": [], "host": None}
        raw_resp = None
        timestamp = None
        
        for rec in records:
            if isinstance(rec, dict):
                if rec.get("a"):
                    if isinstance(rec["a"], list):
                        merged["a"].extend(rec["a"])
                    else:
                        merged["a"].append(rec["a"])
                if rec.get("host") and not merged.get("host"):
                    merged["host"] = rec.get("host")
                
                # ✅ Extract DNS response details for Query ID, Rcode, Opcode
                if rec.get("raw") and not raw_resp:
                    raw_resp = rec.get("raw")
                if rec.get("timestamp") and not timestamp:
                    timestamp = rec.get("timestamp")

        merged["a"] = list({str(x) for x in merged.get("a", []) if x})  # unique, stringified
        
        # ✅ Add structured DNS response data
        if raw_resp:
            merged["raw_resp"] = raw_resp
        if timestamp:
            merged["timestamp"] = timestamp
        
        # Log parsed data
        print(f"   ✅ dnsx for {subdomain}: a_records={merged.get('a')}, host={merged.get('host')}, has_raw_resp={bool(raw_resp)}")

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
        
        # ✅ Add comprehensive flags for full data extraction
        print(f"   🔍 httpx command: echo {subdomain} | httpx -silent -json -tls-probe -title -status-code -tech-detect -web-server -content-length -ip -cname -cdn -follow-redirects -timeout 10")
        
        result = subprocess.run(
            [httpx, "-silent", "-json", "-tls-probe", "-title", "-status-code", 
             "-tech-detect", "-web-server", "-content-length", "-ip", "-cname", 
             "-cdn", "-follow-redirects", "-timeout", "10"],
            input=f"{subdomain}\n".encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=False,
            shell=False,
            timeout=30
        )
        
        if result.returncode != 0 or not result.stdout:
            print(f"   ❌ httpx failed or no output")
            return {"error": "HTTPx failed or no result"}

        decoded = result.stdout.decode(errors='ignore').strip()
        print(f"   📊 httpx stdout length: {len(decoded)}")
        
        if not decoded:
            print(f"   ❌ httpx returned empty output after decode")
            return {"error": "HTTPx returned empty output"}

        records = []
        for line in decoded.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                records.append(rec)
                print(f"   📦 httpx parsed record with tech: {rec.get('tech') or rec.get('technologies')}")
            except json.JSONDecodeError:
                continue

        if not records:
            print(f"   ❌ httpx returned no valid JSON records")
            return {"error": "Invalid NDJSON from HTTPx"}

        rec0 = records[0] if isinstance(records[0], dict) else {}
        
        # ✅ Extract tech array properly
        tech_list = rec0.get("tech") or rec0.get("technologies") or []
        if isinstance(tech_list, str):
            tech_list = [tech_list]
        elif not isinstance(tech_list, list):
            tech_list = []
        
        # Extract TLS data
        tls_data = rec0.get("tls", {})
        tls_version = tls_data.get("version") if isinstance(tls_data, dict) else None
        tls_cipher = tls_data.get("cipher") if isinstance(tls_data, dict) else None
        
        # Log comprehensive parsed data
        print(f"   ✅ httpx for {subdomain}: tech={tech_list}, status={rec0.get('status_code')}, tls_version={tls_version}, tls_cipher={tls_cipher}, webserver={rec0.get('webserver')}")

        return {
            "status_code": rec0.get("status_code"),
            "title": rec0.get("title"),
            "url": rec0.get("url"),
            "tech": tech_list,  # ✅ Always return as list
            "webserver": rec0.get("webserver"),
            "tls": rec0.get("tls"),
            "ip": rec0.get("host"),  # HTTPx returns IP in 'host' field
            "cdn": rec0.get("cdn"),
            "cname": rec0.get("cname"),
            "content_length": rec0.get("content_length"),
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
                recon=True,             # Enable external recon (crt.sh, VirusTotal) to find more subdomains
                silent=True,            # Minimize logging
                threads=30,             # Increased parallel DNS lookups
                timeout=15,             # Individual query timeout (increased)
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
                
                # No heartbeat logging - keep it quiet
                now = time.time()
                if now - last_heartbeat > 15:
                    pass  # Skip the "⏳ Knockpy running..." message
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
            entry["scan_mode"] = "knockpy"  # 🆕 ADD: For statistics filtering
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
        zap_address = os.getenv('ZAP_ADDRESS', 'localhost')
        ZAP_PORT = os.getenv('ZAP_PORT', '8080')
        ZAP_API_KEY = os.getenv('ZAP_API_KEY', '')
        try:
            zap = ZAPv2(apikey=ZAP_API_KEY, proxies={
                'http': f'http://{zap_address}:{ZAP_PORT}',
                'https': f'http://{zap_address}:{ZAP_PORT}'
            })
            zap_version = zap.core.version
            print(f"✅ Connected to ZAP at {zap_address}:{ZAP_PORT} | Version: {zap_version}")
            yield log(f"✅ Connected to ZAP at {zap_address}:{ZAP_PORT} | Version: {zap_version}", level="info")
        except Exception as zap_err:
            zap = None
            error_msg = f"❌ ZAP connection failed at {zap_address}:{ZAP_PORT}: {str(zap_err)[:100]}"
            print(error_msg)
            yield log(error_msg, level="error")
    else:
        print("⚠️  ZAP_ENABLED=false in .env - skipping vulnerability scanning")
        yield log(f"⚠️  ZAP is disabled in .env - skipping active vulnerability scanning", level="warn")

    # ✅ SECOND: Multi-Level HexStrike AI scanning (3 levels like hexstrike_manager)
    msg = f"🔄 Starting HexStrike AI MULTI-LEVEL scanning for {len(results)} subdomains (knockpy mode)..."
    print(msg)
    yield log(msg, level="info")
    
    # Define 3 levels of tools (same as hexstrike_manager.py)
    level_1_tools = ['httpx', 'nmap', 'masscan', 'naabu', 'tlsx', 'whatweb', 'dnsx']
    level_2_tools = ['nuclei', 'gobuster', 'testssl', 'ffuf', 'nikto', 'dirsearch']
    level_3_tools = ['wpscan', 'sqlmap', 'waybackurls', 'gau']
    
    # Create subdomain lookup dict for easy updating across levels
    results_by_domain = {entry.get("domain"): entry for entry in results if entry.get("domain")}
    
    enriched_count = 0
    total_vulns = 0
    total_ports = 0
    
    # LEVEL 1: Discovery & Basic Probing (Fast tools)
    level_1_msg = f"⚡ LEVEL 1: Basic probing with {len(level_1_tools)} tools: {level_1_tools}"
    print(level_1_msg)
    yield log(level_1_msg, level="info")
    
    for idx, entry in enumerate(results):
        try:
            subdomain = entry.get("domain")
            if not subdomain:
                continue
            
            progress_pct = ((idx + 1) / len(results)) * 100
            
            # ✅ LEVEL 1 scan
            queue_msg = f"⚡ Level 1: Queuing scan for subdomain {idx+1}/{len(results)}: {subdomain}"
            print(queue_msg)
            yield log(queue_msg, level="info")
            
            message = f"🎯 Level 1: HexStrike AI scanning {subdomain} with {len(level_1_tools)} tools: {level_1_tools} (knockpy mode)"
            print(message)
            yield log(message, level="info")
            
            # Call hexstrike server ONE TOOL AT A TIME (like hexstrike_manager)
            for tool in level_1_tools:
                try:
                    tool_data = call_hexstrike_server(subdomain, [tool], 1, scan_mode="knockpy")
                    
                    if "error" in tool_data:
                        print(f"   ⚠️ {tool} failed: {tool_data['error'][:100]}")
                        continue
                    
                    # Merge tool data into entry
                    if tool == "httpx":
                        entry["httpx_tech"] = tool_data.get("httpx_tech", [])
                        entry["httpx_status_code"] = tool_data.get("httpx_status_code", 0)
                        entry["httpx_title"] = tool_data.get("httpx_title", "")
                        entry["httpx_webserver"] = tool_data.get("httpx_webserver", "")
                        entry["httpx_content_length"] = tool_data.get("httpx_content_length", 0)
                        for tls_field in ["httpx_tls_version", "httpx_tls_cipher", "httpx_tls_host", "httpx_tls_port",
                                         "httpx_tls_subject_cn", "httpx_tls_issuer_cn", "httpx_tls_probe_status",
                                         "httpx_tls_not_before", "httpx_tls_not_after", "httpx_tls_dns_names"]:
                            if tls_field in tool_data:
                                entry[tls_field] = tool_data[tls_field]
                    
                    elif tool == "dnsx":
                        for dnsx_field in ["dnsx_a", "dnsx_host", "dnsx_raw_resp", "dnsx_timestamp",
                                          "dnsx_status_code", "dnsx_ttl", "dnsx_resolver"]:
                            if dnsx_field in tool_data:
                                entry[dnsx_field] = tool_data[dnsx_field]
                    
                    elif tool in ["nmap", "masscan", "naabu"]:
                        # Merge ports
                        if "ports" in tool_data and tool_data["ports"]:
                            existing_ports = entry.get("ports", [])
                            entry["ports"] = existing_ports + tool_data["ports"]
                            port_nums = [p.get("port") for p in tool_data["ports"] if isinstance(p, dict) and p.get("port")]
                            if port_nums:
                                entry["open_ports"] = sorted(set(entry.get("open_ports", []) + port_nums))
                        if tool == "nmap" and "nmap" in tool_data:
                            entry["nmap"] = tool_data["nmap"]
                    
                    # Merge technologies
                    if "technologies" in tool_data and tool_data["technologies"]:
                        entry.setdefault("technologies", []).extend(tool_data["technologies"])
                    
                    # Merge location
                    if "location" in tool_data:
                        entry["location"] = tool_data["location"]
                    
                    print(f"   ✅ {tool} completed")
                    
                except Exception as tool_err:
                    print(f"   ❌ {tool} error: {str(tool_err)[:100]}")
                    continue
            
            # 🔍 Debug: Log what we collected
            debug_msg = f"   📊 Level 1 collected: ports={len(entry.get('open_ports', []))}, tech={len(entry.get('httpx_tech', []))}, status={entry.get('httpx_status_code')}"
            print(debug_msg)
            yield log(debug_msg, level="info")
            
            # Data already merged above in tool loop
            
            # Initialize vulnerabilities list if not exists
            if "vulnerabilities" not in entry:
                entry["vulnerabilities"] = []
            if "cves" not in entry:
                entry["cves"] = []
            
            completion_msg = f"✅ Level 1 - [{idx+1}/{len(results)}] ({progress_pct:.1f}%) - Completed {subdomain}"
            print(completion_msg)
            yield log(completion_msg, level="info")
            
        except Exception as level1_err:
            error_msg = f"❌ Level 1 error for {entry.get('domain', 'unknown')}: {str(level1_err)}"
            print(f"   {error_msg}")
            yield log(error_msg, level="error")
    
    level_1_complete = f"🏁 Level 1 complete: {len(results)} results"
    print(level_1_complete)
    yield log(level_1_complete, level="info")
    
    # LEVEL 2: Vulnerability Detection (Medium tools)
    level_2_msg = f"🔍 LEVEL 2: Vulnerability scanning with {len(level_2_tools)} tools: {level_2_tools}"
    print(level_2_msg)
    yield log(level_2_msg, level="info")
    
    # FIXED: Intelligent filtering - keep subdomain if ANY data found
    alive_subdomains = []
    for entry in results:
        subdomain = entry.get("domain")
        if not subdomain:
            continue
        # Keep if: httpx worked OR ports found OR DNS resolved OR has any tech
        has_http = entry.get("httpx_status_code", 0) > 0
        has_ports = len(entry.get("ports", [])) > 0 or len(entry.get("open_ports", [])) > 0
        has_dns = len(entry.get("dnsx_a", [])) > 0
        has_tech = len(entry.get("technologies", [])) > 0 or len(entry.get("httpx_tech", [])) > 0
        
        if has_http or has_ports or has_dns or has_tech:
            alive_subdomains.append(entry)
            print(f"✅ {subdomain} marked alive: http={has_http}, ports={has_ports}, dns={has_dns}, tech={has_tech}")
        else:
            # CRITICAL: Still include subdomain for deeper scanning even if Level 1 failed
            print(f"⚠️ {subdomain} no Level 1 data, but including for deeper scan anyway")
            alive_subdomains.append(entry)
    
    if not alive_subdomains:
        alive_subdomains = results  # Final fallback
    
    for idx, entry in enumerate(alive_subdomains):
        try:
            subdomain = entry.get("domain")
            if not subdomain:
                continue
            
            progress_pct = ((idx + 1) / len(alive_subdomains)) * 100
            
            queue_msg = f"⚡ Level 2: Queuing scan for subdomain {idx+1}/{len(alive_subdomains)}: {subdomain}"
            print(queue_msg)
            yield log(queue_msg, level="info")
            
            message = f"🎯 Level 2: HexStrike AI scanning {subdomain} with {len(level_2_tools)} tools: {level_2_tools} (knockpy mode)"
            print(message)
            yield log(message, level="info")
            
            # Call hexstrike server ONE TOOL AT A TIME (like Level 1)
            total_vulns = 0
            total_cves = 0
            for tool in level_2_tools:
                try:
                    tool_data = call_hexstrike_server(subdomain, [tool], 2, scan_mode="knockpy")
                    
                    if "error" in tool_data:
                        print(f"   ⚠️ {tool} failed: {tool_data['error'][:100]}")
                        continue
                    
                    # Merge vulnerabilities
                    if "vulnerabilities" in tool_data and tool_data["vulnerabilities"]:
                        existing_vulns = entry.get("vulnerabilities", [])
                        entry["vulnerabilities"] = existing_vulns + tool_data["vulnerabilities"]
                        total_vulns += len(tool_data["vulnerabilities"])
                    
                    # Merge CVEs
                    if "cves" in tool_data and tool_data["cves"]:
                        existing_cves = entry.get("cves", [])
                        entry["cves"] = existing_cves + tool_data["cves"]
                        total_cves += len(tool_data["cves"])
                    
                    # Merge additional ports
                    if "open_ports" in tool_data and tool_data["open_ports"]:
                        existing_ports = entry.get("open_ports", [])
                        entry["open_ports"] = list(set(existing_ports + tool_data["open_ports"]))
                    
                    print(f"   ✅ {tool} completed")
                    
                except Exception as tool_err:
                    print(f"   ❌ {tool} error: {str(tool_err)[:100]}")
                    continue
            
            # 🔍 Debug: Log what we collected
            debug_msg = f"   📊 Level 2 collected: vulns={len(entry.get('vulnerabilities', []))}, cves={len(entry.get('cves', []))}"
            print(debug_msg)
            yield log(debug_msg, level="info")
            
            completion_msg = f"✅ Level 2 - [{idx+1}/{len(alive_subdomains)}] ({progress_pct:.1f}%) - Completed {subdomain}"
            print(completion_msg)
            yield log(completion_msg, level="info")
            
        except Exception as level2_err:
            error_msg = f"❌ Level 2 error for {entry.get('domain', 'unknown')}: {str(level2_err)}"
            print(f"   {error_msg}")
            yield log(error_msg, level="error")
    
    level_2_complete = f"🏁 Level 2 complete: {len(alive_subdomains)} results"
    print(level_2_complete)
    yield log(level_2_complete, level="info")
    
    # LEVEL 3: Deep Analysis (Advanced tools)
    level_3_msg = f"🎯 LEVEL 3: Deep analysis with {len(level_3_tools)} tools: {level_3_tools}"
    print(level_3_msg)
    yield log(level_3_msg, level="info")
    
    for idx, entry in enumerate(alive_subdomains):
        try:
            subdomain = entry.get("domain")
            if not subdomain:
                continue
            
            progress_pct = ((idx + 1) / len(alive_subdomains)) * 100
            
            queue_msg = f"⚡ Level 3: Queuing scan for subdomain {idx+1}/{len(alive_subdomains)}: {subdomain}"
            print(queue_msg)
            yield log(queue_msg, level="info")
            
            message = f"🎯 Level 3: HexStrike AI scanning {subdomain} with {len(level_3_tools)} tools: {level_3_tools} (knockpy mode)"
            print(message)
            yield log(message, level="info")
            
            # Call hexstrike server ONE TOOL AT A TIME (like Level 1)
            total_vulns = 0
            total_cves = 0
            for tool in level_3_tools:
                try:
                    tool_data = call_hexstrike_server(subdomain, [tool], 3, scan_mode="knockpy")
                    
                    if "error" in tool_data:
                        print(f"   ⚠️ {tool} failed: {tool_data['error'][:100]}")
                        continue
                    
                    # Merge vulnerabilities
                    if "vulnerabilities" in tool_data and tool_data["vulnerabilities"]:
                        existing_vulns = entry.get("vulnerabilities", [])
                        entry["vulnerabilities"] = existing_vulns + tool_data["vulnerabilities"]
                        total_vulns += len(tool_data["vulnerabilities"])
                    
                    # Merge CVEs
                    if "cves" in tool_data and tool_data["cves"]:
                        existing_cves = entry.get("cves", [])
                        entry["cves"] = existing_cves + tool_data["cves"]
                        total_cves += len(tool_data["cves"])
                    
                    print(f"   ✅ {tool} completed")
                    
                except Exception as tool_err:
                    print(f"   ❌ {tool} error: {str(tool_err)[:100]}")
                    continue
            
            # 🔍 Debug: Log what we collected
            debug_msg = f"   📊 Level 3 collected: vulns={len(entry.get('vulnerabilities', []))}, cves={len(entry.get('cves', []))}"
            print(debug_msg)
            yield log(debug_msg, level="info")
            
            completion_msg = f"✅ Level 3 - [{idx+1}/{len(alive_subdomains)}] ({progress_pct:.1f}%) - Completed {subdomain}"
            print(completion_msg)
            yield log(completion_msg, level="info")
            
        except Exception as level3_err:
            error_msg = f"❌ Level 3 error for {entry.get('domain', 'unknown')}: {str(level3_err)}"
            print(f"   {error_msg}")
            yield log(error_msg, level="error")
    
    level_3_complete = f"🏁 Level 3 complete: {len(alive_subdomains)} results"
    print(level_3_complete)
    yield log(level_3_complete, level="info")
    
    # LEVEL 4: ZAP Active Scanning (ENABLED - LOCALHOST CONNECTION)
    if zap:
        level_4_msg = f"🔐 LEVEL 4: ZAP Active Security Scanning on {len(alive_subdomains)} live targets"
        print(level_4_msg)
        yield log(level_4_msg, level="info")
        
        from .zap import run_zap_scan
        
        for idx, entry in enumerate(alive_subdomains):
            try:
                subdomain = entry.get("domain")
                if not subdomain:
                    continue
                
                progress_pct = ((idx + 1) / len(alive_subdomains)) * 100
                
                queue_msg = f"⚡ Level 4: Queuing ZAP scan for subdomain {idx+1}/{len(alive_subdomains)}: {subdomain}"
                print(queue_msg)
                yield log(queue_msg, level="info")
                
                message = f"🎯 Level 4: ZAP Active Security Scanning {subdomain} (knockpy mode)"
                print(message)
                yield log(message, level="info")
                
                # Run ZAP scan using correct API key from ZAP container
                zap_data = run_zap_scan(subdomain, zap_api_key='dvigc843ovpnr2ff4t7444vsku', zap_address='zap', zap_port=8080)
                
                if zap_data.get("error"):
                    warning = f"⚠️ Level 4: ZAP Scan Failed for {subdomain}: {zap_data['error']}"
                    print(f"   {warning}")
                    yield log(warning, level="warn")
                else:
                    entry["zap"] = zap_data
                    alerts_count = len(zap_data.get("alerts", []))
                    
                    # Merge ZAP alerts into vulnerabilities
                    if alerts_count > 0:
                        zap_vulns = [{
                            "name": alert.get("alert", "ZAP Alert"),
                            "severity": alert.get("risk", "info").lower(),
                            "tool": "zap",
                            "description": alert.get("desc", ""),
                            "url": alert.get("url", ""),
                            "solution": alert.get("solution", "")
                        } for alert in zap_data.get("alerts", [])]
                        
                        existing_vulns = entry.get("vulnerabilities", [])
                        entry["vulnerabilities"] = existing_vulns + zap_vulns
                        
                        success_msg = f"⚠️ Level 4: ZAP found {alerts_count} security alerts for {subdomain}"
                        print(f"   {success_msg}")
                        yield log(success_msg, level="warn")
                    else:
                        success_msg = f"✅ Level 4: ZAP scan complete - No vulnerabilities found for {subdomain}"
                        print(f"   {success_msg}")
                        yield log(success_msg, level="info")
                
                completion_msg = f"✅ Level 4 - [{idx+1}/{len(alive_subdomains)}] ({progress_pct:.1f}%) - Completed {subdomain}"
                print(completion_msg)
                yield log(completion_msg, level="info")
                
            except Exception as level4_err:
                error_msg = f"❌ Level 4 ZAP error for {entry.get('domain', 'unknown')}: {str(level4_err)}"
                print(f"   {error_msg}")
                yield log(error_msg, level="error")
        
        level_4_complete = f"🏁 Level 4 (ZAP) complete: {len(alive_subdomains)} results"
        print(level_4_complete)
        yield log(level_4_complete, level="info")
    else:
        skip_msg = "⚠️ ZAP not available, skipping Level 4 active security scanning"
        print(skip_msg)
        yield log(skip_msg, level="warn")
    
    # ✅ FINAL: Store all enriched data in MongoDB
    for idx, entry in enumerate(results):
        try:
            subdomain = entry.get("domain")
            if not subdomain:
                continue
            
            # ✅ Ensure subdomain field for frontend compatibility
            if not entry.get("subdomain"):
                entry["subdomain"] = subdomain
            
            # Add scan metadata
            entry["scan_id"] = scan_id
            entry["scan_mode"] = "knockpy"  # 🆕 ADD: For statistics filtering
            entry["scanned_at"] = datetime.datetime.now(IST).isoformat()
            
            # 🆕 NORMALIZE DATA: Ensure all expected fields exist with proper defaults
            # Fix missing ports data
            if "open_ports" not in entry or entry["open_ports"] is None:
                entry["open_ports"] = []
            if "ports" not in entry or entry["ports"] is None:
                entry["ports"] = []
            if "nmap" not in entry and entry.get("open_ports"):
                # Create nmap structure from open_ports if available
                entry["nmap"] = {"open_ports": entry["open_ports"]}
            
            # Fix missing/empty tech stack - populate from webserver if httpx_tech is empty
            if not entry.get("httpx_tech") or len(entry.get("httpx_tech", [])) == 0:
                webserver = entry.get("httpx_webserver")
                if webserver:
                    entry["httpx_tech"] = [webserver]
                else:
                    entry["httpx_tech"] = []
            
            # Ensure technologies field matches httpx_tech (for frontend compatibility)
            if not entry.get("technologies"):
                entry["technologies"] = entry.get("httpx_tech", [])
            
            # Fix empty location - ensure it exists
            if not entry.get("location"):
                entry["location"] = {
                    "ip": entry.get("ip", [""])[0] if entry.get("ip") else "",
                    "city": "",
                    "country": "",
                    "latitude": 0,
                    "longitude": 0
                }
            elif isinstance(entry["location"], dict):
                # Ensure all location fields exist
                entry["location"].setdefault("city", "")
                entry["location"].setdefault("country", "")
                entry["location"].setdefault("ip", entry.get("ip", [""])[0] if entry.get("ip") else "")
                entry["location"].setdefault("latitude", 0)
                entry["location"].setdefault("longitude", 0)
            
            # Ensure CVEs and vulnerabilities exist
            if "cves" not in entry:
                entry["cves"] = []
            if "vulnerabilities" not in entry:
                entry["vulnerabilities"] = []
            if "total_cves" not in entry:
                entry["total_cves"] = len(entry.get("cves", []))
            
            # Store in MongoDB with all 3 levels of enriched data
            try:
                res = collection.update_one({"domain": subdomain}, {"$set": entry}, upsert=True)
                if res.acknowledged:
                    enriched_count += 1
            except Exception as db_err:
                yield log(f"❌ MongoDB error: {str(db_err)}", level="error")
            
            # Calculate totals
            vuln_count = len(entry.get("vulnerabilities", [])) if entry.get("vulnerabilities") else 0
            port_count = len(entry.get("open_ports", []))
            
            total_vulns += vuln_count
            total_ports += port_count
            
            # ✅ Yield the complete enriched entry as JSON
            try:
                yield json.dumps(entry)
            except Exception as json_err:
                yield log(f"⚠️ Could not serialize entry: {str(json_err)}", level="warn")

        except Exception as entry_err:
            error_msg = f"❌ Error storing {entry.get('domain', 'unknown')}: {str(entry_err)}"
            print(f"   {error_msg}")
            yield log(error_msg, level="error")

    # ✅ Final summary (like hexstrike_manager)
    total_levels = 4 if zap else 3
    msg = f"🎯 🏁 ALL {total_levels} LEVELS COMPLETE! Knockpy processed {enriched_count}/{len(results)} subdomains"
    print(msg)
    yield log(msg, level="success")
    
    summary_msg = f"📊 Knockpy scan summary: subdomains={len(results)}, vulnerabilities={total_vulns}, ports={total_ports}"
    print(summary_msg)
    yield log(summary_msg, level="info")

