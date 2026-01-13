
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
        
        if result.returncode == 0 and result.stdout.strip():
            try:
                return json.loads(result.stdout.strip())
            except json.JSONDecodeError:
                return {"error": "Invalid JSON from DNSx"}
        else:
            return {"error": "DNSx failed or no result"}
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
            [httpx, "-silent", "-json", "-tls-probe"],
            input=subdomain.encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=False,
            shell=False,
            timeout=30
        )
        
        if result.returncode == 0 and result.stdout.strip():
            try:
                decoded = result.stdout.decode(errors='ignore').strip()
                return json.loads(decoded)
            except json.JSONDecodeError:
                return {"error": "Invalid JSON from HTTPx"}
        else:
            return {"error": "HTTPx failed or no result"}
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
            return response.json()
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

    try:
        results = KNOCKPY(domain, recon=True, bruteforce=True)
    except Exception as e:
        yield log(f"❌ Knockpy failed: {str(e)}", level="error")
        print(f"❌ Knockpy failed: {str(e)}")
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

    for idx, entry in enumerate(results):
        try:
            subdomain = entry.get("domain")
            message = f"[{idx+1}/{len(results)}] ▶️ Processing: {subdomain}"
            print(message)
            yield log(message, level="info")
            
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
                        # Flatten TLS fields
                        for subk, subv in v.items():
                            entry[f"httpx_tls_{subk}"] = subv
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

            # ✅ 4. Add scan metadata
            entry["scan_id"] = scan_id
            entry["scanned_at"] = datetime.datetime.now(IST).isoformat()
            
            # Store in MongoDB
            try:
                res = collection.update_one({"domain": subdomain}, {"$set": entry}, upsert=True)
                if res.acknowledged:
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

    print("🏁 Scan & enrichment complete.")
    yield log("🏁 Scan & enrichment complete.", level="success")