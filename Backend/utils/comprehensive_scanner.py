"""
Complete Security Scanner - Integrates all tools for comprehensive vulnerability scanning
Pipeline: Subfinder -> DNSx -> HTTPx -> Nuclei
Additional: ffuf for directory bruteforce, WhatWeb, SSL checks, LLM risk scoring
"""
import subprocess
import json
import tempfile
import os
import ssl
import socket
import requests
from datetime import datetime
from pathlib import Path
from typing import Generator, Dict, List, Optional
import pytz
from .tool_manager import get_tool_manager
from .whatweb import run_whatweb_scan

# Import LLM functions for risk scoring
try:
    from llm.cohere_cve_lookup import get_risk_score_and_suggestions
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False
    print("⚠️ LLM module not available - risk scoring will be skipped")

# Import recursive command execution
try:
    from .subfinder import execute_commands_with_recursion
    RECURSIVE_EXECUTION_AVAILABLE = True
except ImportError:
    RECURSIVE_EXECUTION_AVAILABLE = False
    print("⚠️ Recursive execution not available")

# IST timezone
IST = pytz.timezone("Asia/Kolkata")

def log_message(message: str, level: str = "info", subdomain_index: int = None, total_subdomains: int = None) -> str:
    """Create a log message in SSE format"""
    ist_time = datetime.now(IST).isoformat()
    prefix = f"[{subdomain_index}/{total_subdomains}] " if subdomain_index and total_subdomains else ""
    return f"data: {json.dumps({'type': 'log', 'message': f'{prefix}{message}', 'level': level, 'timestamp': ist_time})}\n\n"


class ComprehensiveScanner:
    """Complete security scanner using all tools in the pipeline"""
    
    def __init__(self):
        self.tool_manager = get_tool_manager()
        self.ensure_tools_installed()
    
    def ensure_tools_installed(self):
        """Ensure all required tools are installed"""
        print("🔧 Checking and installing required tools...")
        results = self.tool_manager.ensure_all_tools()
        
        failed_tools = [tool for tool, status in results.items() if not status]
        if failed_tools:
            print(f"⚠️  Warning: Some tools failed to install: {', '.join(failed_tools)}")
        else:
            print("✅ All tools are ready!")
    
    def run_subfinder(self, domain: str) -> List[str]:
        """
        Run subfinder to enumerate subdomains
        
        Args:
            domain: Target domain
        
        Returns:
            List of discovered subdomains
        """
        subfinder_cmd = self.tool_manager.get_tool_command('subfinder')
        if not subfinder_cmd:
            raise Exception("Subfinder not available")
        
        print(f"🔍 Running Subfinder on {domain}...")
        
        try:
            result = subprocess.run(
                [subfinder_cmd, '-d', domain, '-silent'],
                capture_output=True,
                text=True,
                timeout=300  # 5 minutes timeout
            )
            
            if result.returncode != 0:
                print(f"⚠️  Subfinder warning: {result.stderr}")
            
            subdomains = list(set(result.stdout.strip().splitlines()))
            subdomains = [s.strip() for s in subdomains if s.strip()]
            
            print(f"✅ Subfinder found {len(subdomains)} subdomains")
            return subdomains
            
        except subprocess.TimeoutExpired:
            print("❌ Subfinder timeout after 5 minutes")
            return []
        except Exception as e:
            print(f"❌ Subfinder error: {str(e)}")
            return []
    
    def run_dnsx(self, subdomains: List[str]) -> List[Dict]:
        """
        Run dnsx to resolve DNS records
        
        Args:
            subdomains: List of subdomains to resolve
        
        Returns:
            List of DNS resolution data
        """
        dnsx_cmd = self.tool_manager.get_tool_command('dnsx')
        if not dnsx_cmd or not subdomains:
            return []
        
        print(f"🌐 Running DNSx on {len(subdomains)} subdomains...")
        
        try:
            # Create temp file with subdomains
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
                f.write('\n'.join(subdomains))
                temp_file = f.name
            
            result = subprocess.run(
                [dnsx_cmd, '-l', temp_file, '-json', '-silent', '-a', '-cname', '-mx', '-ns', '-txt', '-resp'],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            # Clean up temp file
            try:
                os.unlink(temp_file)
            except:
                pass
            
            if result.returncode != 0:
                print(f"⚠️  DNSx warning: {result.stderr}")
            
            # Parse JSON output
            dns_results = []
            for line in result.stdout.strip().splitlines():
                if line.strip():
                    try:
                        data = json.loads(line)
                        dns_results.append(data)
                    except json.JSONDecodeError:
                        continue
            
            print(f"✅ DNSx resolved {len(dns_results)} records")
            return dns_results
            
        except subprocess.TimeoutExpired:
            print("❌ DNSx timeout after 5 minutes")
            return []
        except Exception as e:
            print(f"❌ DNSx error: {str(e)}")
            return []
    
    def run_httpx(self, subdomains: List[str]) -> List[Dict]:
        """
        Run httpx to probe HTTP/HTTPS services
        
        Args:
            subdomains: List of subdomains to probe
        
        Returns:
            List of HTTP probe results
        """
        httpx_cmd = self.tool_manager.get_tool_command('httpx')
        if not httpx_cmd or not subdomains:
            return []
        
        print(f"🌐 Running HTTPx on {len(subdomains)} subdomains...")
        
        try:
            # Create temp file with subdomains
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
                f.write('\n'.join(subdomains))
                temp_file = f.name
            
            result = subprocess.run(
                [httpx_cmd, '-l', temp_file, '-json', '-silent', 
                 '-title', '-status-code', '-tech-detect', '-ip', '-cname',
                 '-content-length', '-web-server', '-tls-probe', '-follow-redirects'],
                capture_output=True,
                text=True,
                timeout=600  # 10 minutes for HTTP probing
            )
            
            # Clean up temp file
            try:
                os.unlink(temp_file)
            except:
                pass
            
            if result.returncode != 0:
                print(f"⚠️  HTTPx warning: {result.stderr}")
            
            # Parse JSON output
            http_results = []
            for line in result.stdout.strip().splitlines():
                if line.strip():
                    try:
                        data = json.loads(line)
                        http_results.append(data)
                    except json.JSONDecodeError:
                        continue
            
            print(f"✅ HTTPx probed {len(http_results)} live services")
            return http_results
            
        except subprocess.TimeoutExpired:
            print("❌ HTTPx timeout after 10 minutes")
            return []
        except Exception as e:
            print(f"❌ HTTPx error: {str(e)}")
            return []
    
    def run_nuclei(self, urls: List[str], severity: str = None) -> List[Dict]:
        """
        Run nuclei for vulnerability scanning
        
        Args:
            urls: List of URLs to scan
            severity: Filter by severity (critical, high, medium, low, info)
        
        Returns:
            List of vulnerability findings
        """
        nuclei_cmd = self.tool_manager.get_tool_command('nuclei')
        if not nuclei_cmd or not urls:
            return []
        
        print(f"🔍 Running Nuclei on {len(urls)} URLs...")
        
        try:
            # Create temp file with URLs
            with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
                f.write('\n'.join(urls))
                temp_file = f.name
            
            cmd = [nuclei_cmd, '-l', temp_file, '-json', '-silent']
            
            if severity:
                cmd.extend(['-severity', severity])
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=1800  # 30 minutes for nuclei scanning
            )
            
            # Clean up temp file
            try:
                os.unlink(temp_file)
            except:
                pass
            
            if result.returncode != 0:
                print(f"⚠️  Nuclei warning: {result.stderr}")
            
            # Parse JSON output
            vulnerabilities = []
            for line in result.stdout.strip().splitlines():
                if line.strip():
                    try:
                        data = json.loads(line)
                        vulnerabilities.append(data)
                    except json.JSONDecodeError:
                        continue
            
            print(f"✅ Nuclei found {len(vulnerabilities)} potential vulnerabilities")
            return vulnerabilities
            
        except subprocess.TimeoutExpired:
            print("❌ Nuclei timeout after 30 minutes")
            return []
        except Exception as e:
            print(f"❌ Nuclei error: {str(e)}")
            return []
    
    def run_ffuf(self, url: str, wordlist: str = None) -> List[Dict]:
        """
        Run ffuf for directory/file fuzzing
        
        Args:
            url: Target URL (should contain FUZZ keyword)
            wordlist: Path to wordlist file
        
        Returns:
            List of discovered directories/files
        """
        ffuf_cmd = self.tool_manager.get_tool_command('ffuf')
        if not ffuf_cmd:
            return []
        
        # Use default wordlist if not provided
        if not wordlist:
            # Use common.txt from tools/wordlists if available
            wordlist_path = self.tool_manager.tools_dir / 'wordlists' / 'common.txt'
            if not wordlist_path.exists():
                print("⚠️  No wordlist found for ffuf")
                return []
            wordlist = str(wordlist_path)
        
        print(f"🔍 Running ffuf on {url}...")
        
        try:
            # Create temporary file for JSON output
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w+', suffix='.json', delete=False) as tmp_file:
                json_output_path = tmp_file.name
            
            try:
                result = subprocess.run(
                    [ffuf_cmd, '-u', url, '-w', wordlist, '-o', json_output_path, '-of', 'json', '-mc', 'all', '-fc', '404', '-t', '10'],
                    capture_output=True,
                    text=True,
                    timeout=300  # 5 minutes timeout
                )
                
                if result.returncode != 0:
                    stderr_msg = result.stderr.strip()
                    if stderr_msg:
                        print(f"⚠️  ffuf warning: {stderr_msg}")
                
                # Read JSON output from file
                if os.path.exists(json_output_path):
                    try:
                        with open(json_output_path, 'r') as f:
                            data = json.load(f)
                        results = data.get('results', [])
                        print(f"✅ ffuf found {len(results)} paths")
                        return results
                    except json.JSONDecodeError as je:
                        print(f"❌ ffuf JSON parse error: {str(je)}")
                        # Try to read raw content for debugging
                        try:
                            with open(json_output_path, 'r') as f:
                                content = f.read()
                                print(f"📄 ffuf output (first 500 chars): {content[:500]}")
                        except:
                            pass
                        return []
                    finally:
                        # Clean up temp file
                        try:
                            os.unlink(json_output_path)
                        except:
                            pass
                else:
                    print("❌ ffuf did not create output file")
                    return []
                    
            except subprocess.TimeoutExpired:
                print("❌ ffuf timeout after 5 minutes")
                try:
                    os.unlink(json_output_path)
                except:
                    pass
                return []
                
        except Exception as e:
            print(f"❌ ffuf error: {str(e)}")
            return []
    
    def get_ssl_certificate(self, domain: str) -> Dict:
        """Get SSL certificate details for a domain"""
        try:
            context = ssl.create_default_context()
            with socket.create_connection((domain, 443), timeout=5) as sock:
                with context.wrap_socket(sock, server_hostname=domain) as ssock:
                    cert = ssock.getpeercert()
                    return {
                        "subject_cn": next((t[0][1] for t in cert.get("subject", []) if t[0][0] == "commonName"), None),
                        "issuer_cn": next((t[0][1] for t in cert.get("issuer", []) if t[0][0] == "commonName"), None),
                        "valid_from": cert.get("notBefore"),
                        "valid_to": cert.get("notAfter"),
                        "serial_number": cert.get("serialNumber"),
                        "version": cert.get("version")
                    }
        except Exception as e:
            return {"error": str(e)}
    
    def run_nmap_scan(self, target: str) -> Dict:
        """Run Nmap port scan on a target"""
        try:
            result = subprocess.run(
                ['nmap', '-T4', '-F', target],  # Fast scan, top 100 ports
                capture_output=True,
                text=True,
                timeout=60
            )
            
            open_ports = []
            for line in result.stdout.splitlines():
                if '/tcp' in line and 'open' in line:
                    port = line.split('/')[0].strip()
                    if port.isdigit():
                        open_ports.append(int(port))
            
            return {
                "target": target,
                "open_ports": open_ports,
                "raw_output": result.stdout
            }
        except subprocess.TimeoutExpired:
            return {"target": target, "open_ports": [], "error": "timeout"}
        except Exception as e:
            return {"target": target, "open_ports": [], "error": str(e)}
    
    def run_complete_scan(self, domain: str, collection, scan_id: str = None) -> Generator[str, None, None]:
        """
        Run complete scanning pipeline with streaming updates
        
        Args:
            domain: Target domain to scan
            collection: MongoDB collection to store results
            scan_id: Optional scan ID (auto-generated if not provided)
        
        Yields:
            SSE formatted log messages and results
        """
        if scan_id is None:
            scan_id = datetime.now(IST).strftime("%Y%m%d%H%M%S") + "_" + str(os.urandom(4).hex())
        
        yield log_message(f"🚀 Starting comprehensive scan for: {domain}")
        yield log_message(f"📋 Scan ID: {scan_id}")
        
        # Step 1: Subfinder - Enumerate subdomains
        yield log_message("🔍 Step 1/4: Enumerating subdomains with Subfinder...")
        subdomains = self.run_subfinder(domain)
        
        if not subdomains:
            yield log_message("❌ No subdomains found. Scan aborted.", "error")
            return
        
        yield log_message(f"✅ Found {len(subdomains)} subdomains", "success")
        
        # Step 2: DNSx - Resolve DNS
        yield log_message(f"🌐 Step 2/4: Resolving DNS records with DNSx...")
        dns_results = self.run_dnsx(subdomains)
        
        # Create DNS lookup dictionary
        dns_lookup = {item['host']: item for item in dns_results}
        yield log_message(f"✅ Resolved {len(dns_results)} DNS records", "success")
        
        # Step 3: HTTPx - Probe HTTP/HTTPS
        yield log_message(f"🌐 Step 3/4: Probing HTTP/HTTPS services with HTTPx...")
        http_results = self.run_httpx(subdomains)
        
        # Create HTTP lookup dictionary  
        http_lookup = {}
        live_urls = []
        for item in http_results:
            # Use 'input' (subdomain) as key, not 'host' (IP address)
            input_domain = item.get('input', '')
            if input_domain:
                http_lookup[input_domain] = item
            if item.get('url'):
                live_urls.append(item['url'])
        
        yield log_message(f"✅ Found {len(live_urls)} live HTTP/HTTPS services", "success")
        
        # Step 4: Nuclei - Vulnerability scanning (only on live URLs)
        vulnerabilities_by_host = {}
        if live_urls:
            yield log_message(f"🔍 Step 4/4: Scanning for vulnerabilities with Nuclei...")
            vulnerabilities = self.run_nuclei(live_urls)
            
            # Group vulnerabilities by host
            for vuln in vulnerabilities:
                host = vuln.get('host', vuln.get('matched-at', ''))
                if host:
                    # Extract hostname from URL
                    from urllib.parse import urlparse
                    parsed = urlparse(host)
                    hostname = parsed.netloc or parsed.path
                    
                    if hostname not in vulnerabilities_by_host:
                        vulnerabilities_by_host[hostname] = []
                    vulnerabilities_by_host[hostname].append(vuln)
            
            total_vulns = len(vulnerabilities)
            yield log_message(f"✅ Found {total_vulns} potential vulnerabilities", "success" if total_vulns > 0 else "info")
        else:
            yield log_message(f"⚠️  Step 4/4: Skipping Nuclei (no live services found)", "warn")
        
        # Combine all data and store in MongoDB
        yield log_message(f"💾 Storing results in database...")
        
        total = len(subdomains)
        stored_count = 0
        
        for idx, subdomain in enumerate(subdomains, 1):
            try:
                # Build comprehensive result document
                result_doc = {
                    "scan_id": scan_id,
                    "domain": domain,
                    "subdomain": subdomain,
                    "scanned_at": datetime.now(IST).isoformat(),
                    "found_by": "subfinder"
                }
                
                # Add DNS data
                if subdomain in dns_lookup:
                    dns_data = dns_lookup[subdomain]
                    result_doc.update({
                        f"dnsx_{k}": v for k, v in dns_data.items()
                    })
                    
                    # Extract specific DNS fields for easy access
                    result_doc['dns_a'] = dns_data.get('a', [])
                    result_doc['dns_cname'] = dns_data.get('cname', [])
                    result_doc['dns_mx'] = dns_data.get('mx', [])
                    result_doc['dns_ns'] = dns_data.get('ns', [])
                    result_doc['dns_txt'] = dns_data.get('txt', [])
                
                # Add HTTP data with proper field extraction
                if subdomain in http_lookup:
                    http_data = http_lookup[subdomain]
                    
                    # Store all raw httpx data
                    result_doc.update({
                        f"httpx_{k}": v for k, v in http_data.items()
                    })
                    
                    # Extract commonly used fields for easier frontend access
                    result_doc['httpx_title'] = http_data.get('title', 'N/A')
                    result_doc['httpx_webserver'] = http_data.get('webserver', 'N/A')
                    result_doc['httpx_tech'] = http_data.get('tech', [])
                    result_doc['httpx_status_code'] = http_data.get('status_code')
                    result_doc['httpx_content_length'] = http_data.get('content_length')
                    result_doc['httpx_url'] = http_data.get('url')
                    result_doc['httpx_host'] = http_data.get('host')
                    result_doc['httpx_ip'] = http_data.get('a', [http_data.get('host')] if http_data.get('host') else [])
                    
                    # Extract TLS/SSL details if present
                    if 'tls' in http_data and isinstance(http_data['tls'], dict):
                        tls_data = http_data['tls']
                        # Use tls_version (not version) and don't duplicate tls_ prefix
                        # Try multiple possible keys for TLS version (httpx output varies)
                        result_doc['httpx_tls_version'] = (
                            tls_data.get('tls_version') or tls_data.get('version') or tls_data.get('protocol') or tls_data.get('ssl_version') or 'N/A'
                        )
                        result_doc['httpx_tls_cipher'] = tls_data.get('cipher', 'N/A')
                        result_doc['httpx_tls_host'] = tls_data.get('host', 'N/A')
                        result_doc['httpx_tls_port'] = tls_data.get('port', 'N/A')
                        
                        # Certificate details are directly in tls_data (not nested under 'certificate')
                        result_doc['httpx_tls_subject_cn'] = tls_data.get('subject_cn', 'N/A')
                        result_doc['httpx_tls_subject_an'] = tls_data.get('subject_an', [])
                        result_doc['httpx_tls_subject_dn'] = tls_data.get('subject_dn', 'N/A')
                        result_doc['httpx_tls_issuer_cn'] = tls_data.get('issuer_cn', 'N/A')
                        result_doc['httpx_tls_issuer_org'] = tls_data.get('issuer_org', [])
                        result_doc['httpx_tls_issuer_dn'] = tls_data.get('issuer_dn', 'N/A')
                        result_doc['httpx_tls_not_before'] = tls_data.get('not_before', 'N/A')
                        result_doc['httpx_tls_not_after'] = tls_data.get('not_after', 'N/A')
                        result_doc['httpx_tls_fingerprint_hash'] = tls_data.get('fingerprint_hash', {})
                        result_doc['httpx_tls_wildcard_certificate'] = tls_data.get('wildcard_certificate', False)
                        result_doc['httpx_tls_probe_status'] = tls_data.get('probe_status', False)
                    
                    # Add SSL certificate using socket method as fallback
                    if http_data.get('url', '').startswith('https://'):
                        cert_data = self.get_ssl_certificate(subdomain)
                        result_doc['ssl_certificate'] = cert_data
                
                # Run WhatWeb scan for technology detection
                try:
                    whatweb_data = run_whatweb_scan(subdomain)
                    result_doc['whatweb'] = whatweb_data
                    
                    # Extract technologies from WhatWeb if successful
                    if isinstance(whatweb_data, dict) and 'plugins' in whatweb_data:
                        result_doc['whatweb_technologies'] = list(whatweb_data['plugins'].keys())
                except Exception as whatweb_err:
                    result_doc['whatweb'] = {"error": str(whatweb_err)}
                
                # Add vulnerabilities
                if subdomain in vulnerabilities_by_host:
                    result_doc['vulnerabilities'] = vulnerabilities_by_host[subdomain]
                    result_doc['vulnerability_count'] = len(vulnerabilities_by_host[subdomain])
                    
                    # Extract CVEs from vulnerabilities
                    cves = []
                    for vuln in vulnerabilities_by_host[subdomain]:
                        # Try to extract CVE IDs from vulnerability data
                        if 'info' in vuln and isinstance(vuln['info'], dict):
                            cve_list = vuln['info'].get('classification', {}).get('cve-id', [])
                            if isinstance(cve_list, list):
                                cves.extend(cve_list)
                            elif isinstance(cve_list, str):
                                cves.append(cve_list)
                        # Also check for CVE in tags
                        if 'info' in vuln and 'tags' in vuln['info']:
                            tags = vuln['info']['tags']
                            if isinstance(tags, list):
                                for tag in tags:
                                    if tag.upper().startswith('CVE-'):
                                        cves.append(tag.upper())
                    result_doc['cves'] = list(set(cves))  # Remove duplicates
                else:
                    result_doc['vulnerabilities'] = []
                    result_doc['vulnerability_count'] = 0
                    result_doc['cves'] = []
                
                # Run Nmap port scan automatically
                executed_commands = []
                try:
                    nmap_result = self.run_nmap_scan(subdomain)
                    result_doc['nmap'] = nmap_result
                    executed_commands.append({
                        "tool": "nmap",
                        "command": f"nmap -T4 -F {subdomain}",
                        "open_ports": nmap_result.get('open_ports', []),
                        "raw_output": nmap_result.get('raw_output', '')
                    })
                except Exception as nmap_err:
                    result_doc['nmap'] = {"target": subdomain, "open_ports": [], "error": str(nmap_err)}
                
                # Run FFUF directory bruteforce automatically on live URLs
                if subdomain in http_lookup and http_lookup[subdomain].get('url'):
                    try:
                        url = http_lookup[subdomain]['url']
                        ffuf_url = f"{url}/FUZZ"
                        ffuf_results = self.run_ffuf(ffuf_url)
                        result_doc['ffuf'] = {
                            "url": url,
                            "results": ffuf_results,
                            "match_count": len(ffuf_results)
                        }
                        executed_commands.append({
                            "tool": "ffuf",
                            "command": f"ffuf -u {ffuf_url} -w common.txt",
                            "matches": len(ffuf_results),
                            "raw_results": ffuf_results
                        })
                    except Exception as ffuf_err:
                        result_doc['ffuf'] = {"url": url, "results": [], "error": str(ffuf_err)}
                else:
                    result_doc['ffuf'] = {"results": []}
                
                # Store executed commands (both generic and tree-shaped for frontend compatibility)
                result_doc['executed_commands'] = executed_commands
                # Frontend TreeCommandViewer expects `level_1_executed_commands` for display
                if executed_commands and not result_doc.get('level_1_executed_commands'):
                    result_doc['level_1_executed_commands'] = executed_commands
                
                # LLM Risk Scoring
                if LLM_AVAILABLE:
                    try:
                        risk_summary = get_risk_score_and_suggestions(result_doc)
                        result_doc['risk_score'] = risk_summary.get("risk_score", 0)
                        result_doc['risk_reason'] = risk_summary.get("reason", "Not analyzed")
                        result_doc['risk_suggestions'] = risk_summary.get("suggestions", [])
                        result_doc['risk_tests'] = risk_summary.get("tests", [])
                        
                        # Extract suggested commands from risk tests if available
                        suggested_commands = []
                        if 'tests' in risk_summary and isinstance(risk_summary['tests'], list):
                            # Sort commands by level: Level 1 first, then Level 2, then Level 3
                            all_commands = risk_summary['tests'][:15]
                            level1 = [cmd for cmd in all_commands if cmd.startswith('Level 1:')]
                            level2 = [cmd for cmd in all_commands if cmd.startswith('Level 2:')]
                            level3 = [cmd for cmd in all_commands if cmd.startswith('Level 3:')]
                            suggested_commands = level1 + level2 + level3  # Level-wise order
                        result_doc['suggested_commands'] = suggested_commands
                    except Exception as llm_err:
                        result_doc['risk_score'] = 0
                        result_doc['risk_reason'] = f"LLM analysis failed: {str(llm_err)}"
                        result_doc['suggested_commands'] = []
                else:
                    result_doc['risk_score'] = 0
                    result_doc['risk_reason'] = "LLM not available"
                    result_doc['suggested_commands'] = []
                
                # � Store in MongoDB IMMEDIATELY (before recursive execution)
                collection.update_one(
                    {"scan_id": scan_id, "subdomain": subdomain},
                    {"$set": result_doc},
                    upsert=True
                )
                stored_count += 1
                yield log_message(f"💾 Initial data stored for {subdomain}", "info", idx, total)
                
                # Yield the result document immediately so frontend shows card
                yield f"data: {json.dumps(result_doc)}\n\n"
                
                # 🔄 RECURSIVE COMMAND EXECUTION (3 levels deep)
                if RECURSIVE_EXECUTION_AVAILABLE:
                    yield log_message(f"🚀 Starting recursive command execution for {subdomain}...", "info", idx, total)
                    try:
                        # Execute commands recursively (Level 1 uses risk_tests as seeds)
                        for log_entry in execute_commands_with_recursion(result_doc, level=1, max_level=3):
                            # Forward log messages from recursive execution
                            if isinstance(log_entry, str) and log_entry.startswith('data:'):
                                yield log_entry
                        
                        yield log_message(f"🏆 Completed all recursive levels for {subdomain}", "success", idx, total)
                    except Exception as rec_err:
                        yield log_message(f"❌ Recursive execution failed for {subdomain}: {str(rec_err)}", "error", idx, total)
                else:
                    yield log_message(f"⚠️ Recursive execution not available for {subdomain}", "warn", idx, total)
                
                # Update MongoDB with final results after recursive execution
                collection.update_one(
                    {"scan_id": scan_id, "subdomain": subdomain},
                    {"$set": result_doc},
                    upsert=True
                )
                yield log_message(f"💾 Final results updated for {subdomain}", "info", idx, total)
                
                # Yield progress update every 10 subdomains
                if idx % 10 == 0 or idx == total:
                    yield log_message(f"💾 Processed {stored_count}/{total} subdomains", None, idx, total)
                
            except Exception as e:
                yield log_message(f"❌ Error storing {subdomain}: {str(e)}", "error", idx, total)
                continue
        
        # Final summary
        yield log_message(f"✅ Scan complete! Stored {stored_count}/{total} results", "success")
        yield log_message(f"📊 Summary: {len(subdomains)} subdomains, {len(live_urls)} live services, {len(vulnerabilities_by_host)} with vulnerabilities")


def run_comprehensive_scan_streaming(domain: str, collection, scan_id: str = None) -> Generator[str, None, None]:
    """
    Convenience function to run comprehensive scan
    
    Args:
        domain: Target domain
        collection: MongoDB collection
        scan_id: Optional scan ID
    
    Yields:
        SSE formatted messages
    """
    scanner = ComprehensiveScanner()
    yield from scanner.run_complete_scan(domain, collection, scan_id)


if __name__ == "__main__":
    # Test the scanner
    print("🧪 Testing Comprehensive Scanner...")
    scanner = ComprehensiveScanner()
    print("✅ Scanner initialized successfully!")
