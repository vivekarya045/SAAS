#!/usr/bin/env python3
"""
HexStrike AI Server - Intelligent Security Scanner
"""

import argparse
import os
import logging
from flask import Flask, request, jsonify
from datetime import datetime
import subprocess
import re
import json
import requests
import socket
from concurrent.futures import ThreadPoolExecutor, as_completed

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)


def _get_ip_geolocation(ip: str) -> dict:
    """Get geolocation data for an IP using multi-API fallback chain for reliability."""
    fallback = {"ip": ip or "", "country": "", "city": "", "latitude": 0.0, "longitude": 0.0}
    if not ip:
        return fallback

    # ── API 1: ip-api.com (free, 45 req/min) ─────────────────────────
    try:
        r = requests.get(
            f"http://ip-api.com/json/{ip}?fields=status,country,city,lat,lon",
            timeout=5,
        )
        if r.status_code == 200:
            d = r.json()
            if d.get("status") == "success":
                result = {"ip": ip, "country": d.get("country", ""), "city": d.get("city", ""),
                          "latitude": d.get("lat", 0.0), "longitude": d.get("lon", 0.0)}
                logger.info(f"📍 Geo({ip}): {result['city']}, {result['country']} [ip-api]")
                return result
    except Exception:
        pass

    # ── API 2: ipwho.is (unlimited, no key) ──────────────────────────
    try:
        r = requests.get(f"http://ipwho.is/{ip}", timeout=5)
        if r.status_code == 200:
            d = r.json()
            if d.get("success"):
                result = {"ip": ip, "country": d.get("country", ""), "city": d.get("city", ""),
                          "latitude": d.get("latitude", 0.0), "longitude": d.get("longitude", 0.0)}
                logger.info(f"📍 Geo({ip}): {result['city']}, {result['country']} [ipwho.is]")
                return result
    except Exception:
        pass

    # ── API 3: freeipapi.com (no key) ────────────────────────────────
    try:
        r = requests.get(f"https://freeipapi.com/api/json/{ip}", timeout=5)
        if r.status_code == 200:
            d = r.json()
            result = {"ip": ip, "country": d.get("countryName", ""), "city": d.get("cityName", ""),
                      "latitude": d.get("latitude", 0.0), "longitude": d.get("longitude", 0.0)}
            if result["country"]:
                logger.info(f"📍 Geo({ip}): {result['city']}, {result['country']} [freeipapi]")
                return result
    except Exception:
        pass

    logger.warning(f"⚠️ All geolocation APIs failed for {ip}")
    return fallback


# Available security tools - Complete arsenal for comprehensive scanning
AVAILABLE_TOOLS = {
    # Discovery & Enumeration
    "subfinder": {"category": "discovery", "speed": "fast", "priority": 1},
    "httpx": {"category": "verification", "speed": "fast", "priority": 1},
    "nuclei": {"category": "vulnerability", "speed": "fast", "priority": 1},
    "whatweb": {"category": "fingerprint", "speed": "fast", "priority": 2},
    "nmap": {"category": "scanning", "speed": "medium", "priority": 2},
    "naabu": {"category": "scanning", "speed": "fast", "priority": 2},
    "dnsx": {"category": "dns", "speed": "fast", "priority": 1},
    "ffuf": {"category": "fuzzing", "speed": "medium", "priority": 2},
    "nikto": {"category": "vulnerability", "speed": "medium", "priority": 3},
    # Advanced Tools
    "amass": {"category": "discovery", "speed": "slow", "priority": 3},
    "gobuster": {"category": "fuzzing", "speed": "medium", "priority": 2},
    "wpscan": {"category": "cms", "speed": "medium", "priority": 3},
    "testssl": {"category": "ssl", "speed": "medium", "priority": 3},
    "tlsx": {"category": "ssl", "speed": "fast", "priority": 2},
    "sqlmap": {"category": "exploitation", "speed": "slow", "priority": 3},
    "masscan": {"category": "scanning", "speed": "fast", "priority": 2},
    "dirsearch": {"category": "fuzzing", "speed": "medium", "priority": 2},
    "waybackurls": {"category": "recon", "speed": "fast", "priority": 2},
    "gau": {"category": "recon", "speed": "fast", "priority": 2}
}


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "server": "hexstrike-ai",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "tools_available": len(AVAILABLE_TOOLS)
    })


@app.route('/api/analyze', methods=['POST'])
def analyze_target():
    """🧠 AI-powered target analysis with full intelligence"""
    data = request.get_json()
    target = data.get('target', '')
    
    logger.info(f"🧠 HexStrike AI analyzing target: {target}")
    
    # Real AI Analysis - Get target intelligence
    analysis = _perform_ai_analysis(target)
    
    logger.info(f"📊 AI Analysis Result: {analysis}")
    return jsonify(analysis)


def _perform_ai_analysis(target: str) -> dict:
    """
    🧠 REAL AI-POWERED ANALYSIS
    Analyzes target to determine:
    1. Target classification (domain/IP/subdomain/service)
    2. Risk profile (public/private/edge-case)
    3. Likely technologies/services
    4. Recommended attack vectors
    5. Optimal tool selection based on intelligence
    """
    analysis = {
        "target": target,
        "timestamp": datetime.utcnow().isoformat(),
        "confidence": 0.85,
        "analysis_engine": "hexstrike-ai-v2"
    }
    
    # STEP 1: Target Classification
    target_type = _classify_target(target)
    analysis["target_type"] = target_type  # domain, ip, service, subdomain, etc
    
    # STEP 2: Quick reconnaissance to inform tool selection
    recon_data = _quick_recon(target)
    analysis["recon_data"] = recon_data
    
    # STEP 3: Risk Assessment
    risk_data = _assess_risk(target, recon_data, target_type)
    analysis["risk_assessment"] = risk_data
    analysis["risk_level"] = risk_data["level"]  # critical, high, medium, low, minimal
    
    # STEP 4: Technology Detection (for tool selection)
    detected_techs = _detect_technologies_quick(target, recon_data)
    analysis["detected_technologies"] = detected_techs
    
    # STEP 5: AI-Driven Tool Recommendations
    recommended_tools = _select_optimal_tools_ai(target, target_type, risk_data, detected_techs, recon_data)
    analysis["recommended_tools"] = recommended_tools
    
    # STEP 6: Attack Vector Analysis
    attack_vectors = _analyze_attack_vectors(target, detected_techs, recon_data, target_type)
    analysis["attack_vectors"] = attack_vectors
    
    # STEP 7: Scan Strategy
    scan_strategy = _determine_scan_strategy(target_type, risk_data, recon_data)
    analysis["scan_strategy"] = scan_strategy
    
    # STEP 8: Estimated Coverage & Duration
    analysis["estimated_duration"] = _estimate_duration(recommended_tools, target_type)
    analysis["coverage_score"] = _calculate_coverage_score(recommended_tools, scan_strategy)
    
    logger.info(f"✅ AI Analysis complete for {target}: Risk={analysis['risk_level']}, Tools={len(recommended_tools)}, Coverage={analysis['coverage_score']}%")
    return analysis


def _classify_target(target: str) -> str:
    """Classify what kind of target this is"""
    # Check if IP
    if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', target):
        return "ip_address"
    
    # Check if subdomain (has multiple dots)
    if target.count('.') > 1:
        return "subdomain"
    
    # Check if service (has port)
    if ':' in target:
        return "service_with_port"
    
    # Default: domain
    return "domain"


def _quick_recon(target: str) -> dict:
    """Quick reconnaissance to gather basic intelligence"""
    recon = {
        "dns_resolved": False,
        "http_accessible": False,
        "https_accessible": False,
        "open_ports": [],
        "common_services": [],
        "cdn_detected": False,
        "waf_detected": False,
        "cloud_provider": None
    }
    
    # Extract domain from target
    domain = target.split(':')[0].replace('http://', '').replace('https://', '')
    
    # Quick DNS check
    try:
        dns_result = subprocess.run(
            f"nslookup {domain}",
            shell=True,
            capture_output=True,
            text=True,
            timeout=10
        )
        if dns_result.returncode == 0 and "Name:" in dns_result.stdout:
            recon["dns_resolved"] = True
            logger.info(f"✅ DNS resolved for {domain}")
    except:
        pass
    
    # Quick HTTP check
    try:
        resp = requests.head(f"http://{domain}", timeout=5, allow_redirects=True)
        recon["http_accessible"] = True
        recon["common_services"].append("http")
        logger.info(f"✅ HTTP accessible on {domain}")
    except:
        pass
    
    # Quick HTTPS check
    try:
        resp = requests.head(f"https://{domain}", timeout=5, allow_redirects=True)
        recon["https_accessible"] = True
        recon["common_services"].append("https")
        logger.info(f"✅ HTTPS accessible on {domain}")
    except:
        pass
    
    # Detect common services
    for port in [21, 22, 23, 25, 53, 80, 110, 143, 443, 445, 3306, 5432, 8080, 8443]:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((domain, port))
            if result == 0:
                recon["open_ports"].append(port)
                service_name = {21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns", 
                               80: "http", 110: "pop3", 143: "imap", 443: "https", 445: "smb",
                               3306: "mysql", 5432: "postgres", 8080: "http-alt", 8443: "https-alt"}.get(port, f"port{port}")
                if service_name not in recon["common_services"]:
                    recon["common_services"].append(service_name)
                logger.info(f"✅ Open port detected: {port}")
            sock.close()
        except:
            pass
    
    # WAF/CDN Detection
    if recon["http_accessible"]:
        try:
            resp = requests.get(f"http://{domain}", timeout=5)
            if any(waf in resp.headers.get('Server', '').lower() for waf in ['cloudflare', 'akamai', 'cloudfront', 'mod_security']):
                recon["waf_detected"] = True
            if 'cloudflare' in resp.headers.get('Server', '').lower():
                recon["cdn_detected"] = True
                recon["cloud_provider"] = "cloudflare"
        except:
            pass
    
    return recon


def _assess_risk(target: str, recon_data: dict, target_type: str) -> dict:
    """AI-based risk assessment"""
    risk = {
        "level": "medium",
        "factors": [],
        "score": 50,
        "vulnerabilities_expected": []
    }
    
    # Risk factors
    if target_type == "ip_address":
        risk["score"] += 10
        risk["factors"].append("Direct IP access (higher exposure)")
    
    if recon_data["open_ports"]:
        risk["score"] += 5 * len(recon_data["open_ports"])
        risk["factors"].append(f"Multiple open ports: {recon_data['open_ports']}")
    
    if recon_data["http_accessible"] and recon_data["https_accessible"]:
        risk["score"] += 15
        risk["factors"].append("Both HTTP and HTTPS available")
    
    if recon_data["waf_detected"]:
        risk["score"] += 10
        risk["factors"].append("WAF detected - defended infrastructure")
    
    if recon_data["cdn_detected"]:
        risk["score"] -= 5
        risk["factors"].append("CDN detected - may hide true infrastructure")
    
    # Common services indicate vulnerabilities
    if "ftp" in recon_data["common_services"]:
        risk["vulnerabilities_expected"].append("FTP - credential stuffing, weak auth")
    if "ssh" in recon_data["common_services"]:
        risk["vulnerabilities_expected"].append("SSH - brute force, key exchange issues")
    if "mysql" in recon_data["common_services"]:
        risk["vulnerabilities_expected"].append("MySQL - SQL injection, weak creds")
    if "postgres" in recon_data["common_services"]:
        risk["vulnerabilities_expected"].append("PostgreSQL - SQL injection")
    
    # Determine risk level
    if risk["score"] >= 80:
        risk["level"] = "critical"
    elif risk["score"] >= 60:
        risk["level"] = "high"
    elif risk["score"] >= 40:
        risk["level"] = "medium"
    elif risk["score"] >= 20:
        risk["level"] = "low"
    else:
        risk["level"] = "minimal"
    
    logger.info(f"🎯 Risk Assessment: {risk['level']} (score: {risk['score']})")
    return risk


def _detect_technologies_quick(target: str, recon_data: dict) -> list:
    """Quickly detect technologies on target"""
    techs = []
    
    # Service-based tech detection
    if "http" in recon_data["common_services"]:
        techs.append("web_server")
    if "mysql" in recon_data["common_services"]:
        techs.append("mysql_database")
    if "postgres" in recon_data["common_services"]:
        techs.append("postgresql_database")
    if "ssh" in recon_data["common_services"]:
        techs.append("ssh_service")
    if "ftp" in recon_data["common_services"]:
        techs.append("ftp_service")
    
    # Quick tech fingerprinting if HTTP accessible
    if recon_data["http_accessible"]:
        try:
            resp = requests.get(f"http://{target}", timeout=5)
            server = resp.headers.get('Server', '').lower()
            if 'apache' in server:
                techs.append("apache")
            if 'nginx' in server:
                techs.append("nginx")
            if 'microsoft' in server or 'iis' in server:
                techs.append("iis")
            if 'php' in resp.text.lower() or 'php' in server:
                techs.append("php")
            if 'asp' in server or 'asp.net' in server:
                techs.append("aspnet")
            if 'node' in server or 'express' in server:
                techs.append("nodejs")
        except:
            pass
    
    return list(set(techs))


def _select_optimal_tools_ai(target: str, target_type: str, risk_data: dict, 
                             detected_techs: list, recon_data: dict) -> list:
    """🧠 AI intelligence: Select optimal tools based on target analysis"""
    logger.info(f"🧠 AI selecting optimal tools for {target}")
    
    selected_tools = []
    tool_scores = {}
    
    # Tool effectiveness matrix based on target characteristics
    tools_for_type = {
        "domain": ["subfinder", "httpx", "dnsx", "waybackurls"],
        "ip_address": ["nmap", "naabu", "masscan"],
        "service_with_port": ["nmap", "httpx", "tlsx"],
        "subdomain": ["httpx", "nuclei", "testssl"]
    }
    
    # Always start with type-specific tools
    if target_type in tools_for_type:
        selected_tools.extend(tools_for_type[target_type])
    
    # Risk-aware tool selection
    if risk_data["level"] in ["critical", "high"]:
        # For risky targets, use comprehensive tools
        selected_tools.extend(["nuclei", "testssl", "nikto", "ffuf"])
    elif risk_data["level"] == "medium":
        # Medium risk: balanced approach
        selected_tools.extend(["nuclei", "whatweb", "dirsearch"])
    else:
        # Low risk: quick scan
        selected_tools.extend(["whatweb", "httpx"])
    
    # Technology-based tool selection
    for tech in detected_techs:
        if "mysql" in tech:
            selected_tools.extend(["sqlmap", "nmap"])
        if "ssh" in tech:
            selected_tools.extend(["nmap", "naabu"])
        if "web_server" in tech:
            selected_tools.extend(["ffuf", "gobuster", "testssl", "nuclei"])
        if "ftp" in tech:
            selected_tools.extend(["nmap", "naabu"])
    
    # Open ports influence tool selection
    if recon_data["open_ports"]:
        if 443 in recon_data["open_ports"]:
            selected_tools.append("tlsx")
        if 22 in recon_data["open_ports"]:
            selected_tools.append("nmap")
        if 3306 in recon_data["open_ports"] or 5432 in recon_data["open_ports"]:
            selected_tools.append("sqlmap")
    
    # Remove duplicates, deduplicate, limit to 10 best tools
    selected_tools = list(dict.fromkeys(selected_tools))[:12]
    
    logger.info(f"✅ AI selected {len(selected_tools)} tools: {selected_tools}")
    return selected_tools


def _analyze_attack_vectors(target: str, detected_techs: list, recon_data: dict, target_type: str) -> list:
    """Analyze likely attack vectors based on intelligence"""
    vectors = []
    
    # Technology-based vectors
    if "web_server" in detected_techs:
        vectors.extend(["Web Fuzzing", "SQL Injection", "Template Injection", "XXE"])
    if "mysql_database" in detected_techs:
        vectors.append("SQL Injection")
    if "ssh_service" in detected_techs:
        vectors.extend(["SSH Brute Force", "Key Exchange Weaknesses"])
    if "ftp_service" in detected_techs:
        vectors.extend(["FTP Brute Force", "Anonymous Access"])
    
    # Port-based vectors
    if 3306 in recon_data["open_ports"]:  # MySQL
        vectors.append("Direct Database Attack")
    if 445 in recon_data["open_ports"]:  # SMB
        vectors.extend(["SMB Exploitation", "Ransomware"])
    
    return list(set(vectors))


def _determine_scan_strategy(target_type: str, risk_data: dict, recon_data: dict) -> str:
    """Determine optimal scan strategy"""
    if risk_data["level"] in ["critical", "high"]:
        return "comprehensive_aggressive"
    elif target_type == "ip_address":
        return "port_focused"
    elif "web_server" in []:  # placeholder
        return "web_focused"
    else:
        return "balanced"


def _estimate_duration(tools: list, target_type: str) -> str:
    """Estimate scan duration based on tools and target"""
    base_time = 5  # minutes
    tool_time = len(tools) * 2
    
    if target_type == "ip_address":
        tool_time *= 2  # IPs take longer
    
    total = base_time + tool_time
    
    if total < 10:
        return "5-10 minutes"
    elif total < 30:
        return "10-30 minutes"
    elif total < 60:
        return "30-60 minutes"
    else:
        return "1-3 hours"


def _calculate_coverage_score(tools: list, strategy: str) -> int:
    """Calculate scan coverage percentage"""
    base_score = 40
    
    # Tool diversity increases coverage
    tool_categories = {
        "discovery": ["subfinder", "dnsx", "amass"],
        "web": ["httpx", "whatweb", "ffuf", "dirsearch"],
        "vulnerability": ["nuclei", "testssl", "nikto"],
        "port_scan": ["nmap", "naabu", "masscan"],
        "deep": ["sqlmap", "wpscan", "xsstrike"]
    }
    
    covered_categories = set()
    for tool in tools:
        for category, tool_list in tool_categories.items():
            if tool in tool_list:
                covered_categories.add(category)
    
    coverage = base_score + (len(covered_categories) * 12)
    return min(coverage, 100)


@app.route('/api/tools', methods=['GET'])
def get_available_tools():
    """Get list of available security tools"""
    return jsonify({
        "tools": AVAILABLE_TOOLS,
        "total_count": len(AVAILABLE_TOOLS)
    })


@app.route('/api/tools/optimal', methods=['POST'])
def get_optimal_tools():
    """🧠 AI INTELLIGENCE: Get AI-selected optimal tools based on comprehensive analysis"""
    data = request.get_json()
    target = data.get('target', '')
    scan_type = data.get('scan_type', 'comprehensive')
    level = data.get('level', 1)
    
    logger.info(f"🧠 AI selecting optimal tools for {target} | Level: {level}")
    
    # Perform AI analysis to get recommendations
    ai_analysis = _perform_ai_analysis(target)
    recommended_tools = ai_analysis.get("recommended_tools", [])
    
    # Build tool parameters dynamically
    tool_params = {}
    for tool in recommended_tools[:10]:  # Limit to top 10
        if tool == "httpx":
            tool_params["httpx"] = {"threads": 50, "timeout": 15, "retries": 2}
        elif tool == "nuclei":
            tool_params["nuclei"] = {"threads": 25, "timeout": 30, "severity": "critical,high,medium"}
        elif tool == "nmap":
            tool_params["nmap"] = {"scan_type": "comprehensive", "timeout": 90}
        elif tool == "sqlmap":
            tool_params["sqlmap"] = {"threads": 5, "timeout": 180, "level": 2}
        elif tool == "testssl":
            tool_params["testssl"] = {"timeout": 120}
        elif tool == "masscan":
            tool_params["masscan"] = {"rate": 1000, "timeout": 60}
    
    return jsonify({
        "target": target,
        "scan_type": scan_type,
        "level": level,
        "recommended_tools": recommended_tools[:12],
        "tool_count": len(recommended_tools),
        "parameters": tool_params,
        "ai_analysis": {
            "risk_level": ai_analysis.get("risk_level"),
            "target_type": ai_analysis.get("target_type"),
            "coverage_score": ai_analysis.get("coverage_score"),
            "attack_vectors": ai_analysis.get("attack_vectors", [])[:5]
        },
        "execution_mode": "parallel",
        "max_concurrent_tools": 8
    })


@app.route('/api/scan/subdomain', methods=['POST'])
def scan_subdomain():
    """Execute scan on a subdomain with real tools - UNIFIED + AI-ENHANCED"""
    try:
        data = request.get_json()
        subdomain = data.get('subdomain', '')
        tools = data.get('tools', [])

        # ── Step 0: DNS pre-check — skip NXDOMAIN subdomains quickly ──
        resolved_ips = _resolve_ips(subdomain)
        dns_resolved = len(resolved_ips) > 0
        logger.info(f"🔎 DNS check for {subdomain}: resolved={dns_resolved}, IPs={resolved_ips}")

        if not dns_resolved:
            # NXDOMAIN — don't waste time running 30 tools on non-existent host
            logger.warning(f"⛔ {subdomain} NXDOMAIN — skipping tool execution")
            geo = {}
            nxdomain_results = {
                "subdomain": subdomain,
                "vulnerabilities": [],
                "ports": [],
                "open_ports": [],
                "technologies": [],
                "scan_completed": True,
                "httpx_status_code": 0,
                "httpx_content_length": 0,
                "httpx_title": "NXDOMAIN - Host Not Found",
                "httpx_webserver": "",
                "httpx_tech": [],
                "httpx_tls_probe_status": False,
                "httpx_a": [],
                "dnsx_a": [],
                "dnsx_host": subdomain,
                "location": geo,
                "nxdomain": True,
                "tool_outputs": {},
            }
            nxdomain_results["risk_analysis"] = {
                "risk_score": 0,
                "risk_level": "NONE",
                "summary": f"{subdomain} does not resolve (NXDOMAIN). No attack surface.",
                "identified_risks": ["Host does not resolve — no active services found"],
                "recommended_fixes": ["Remove stale DNS record if subdomain is no longer needed"],
            }
            return jsonify(nxdomain_results)

        # ── AI-enhanced tool selection ──────────────────────────────────
        # Priority order: critical tools first so they get thread pool slots immediately
        CORE_BASELINE = [
            'httpx', 'dnsx', 'naabu', 'nmap',       # Phase 1: probe + ports (fastest)
            'tlsx', 'whatweb', 'nuclei',              # Phase 2: TLS + tech + vulns
            'ffuf', 'dirsearch',                      # Phase 3: directory brute
        ]
        EXTENDED_SET = [
            'wafw00f', 'nikto', 'curl', 'gobuster',  # Only tools with dedicated runners
            'testssl',
        ]
        if not tools or set(tools) <= {'httpx', 'nuclei'}:
            logger.info(f"🧠 No/minimal tools for {subdomain} — auto-selecting FULL arsenal")
            tools = CORE_BASELINE + EXTENDED_SET

        # De-duplicate tools while preserving order
        tools = list(dict.fromkeys(tools))
        
        logger.info(f"🔧 HexStrike executing {len(tools)} tools on {subdomain} (IPs: {resolved_ips})")
        
        results = {
            "subdomain": subdomain,
            "vulnerabilities": [],
            "ports": [],
            "open_ports": [],
            "technologies": [],
            "scan_completed": True,
            "httpx_status_code": 0,
            "httpx_content_length": 0,
            "httpx_title": "",
            "httpx_webserver": "",
            "httpx_tech": [],
            "httpx_tls_probe_status": False,
            "tool_outputs": {},
            # Pre-seed DNS results so location/IP always available
            "dnsx_a": resolved_ips,
            "httpx_a": resolved_ips,
        }

        # Pre-seed geolocation from resolved IPs immediately
        if resolved_ips:
            results["location"] = _get_ip_geolocation(resolved_ips[0])
            logger.info(f"📍 Pre-seeded location for {subdomain}: {results['location'].get('city', 'N/A')}, {results['location'].get('country', 'N/A')}")
        
        # Execute each tool and collect results
        tool_workers = 8
        with ThreadPoolExecutor(max_workers=min(tool_workers, len(tools))) as executor:
            futures = {executor.submit(_execute_tool_real, tool, subdomain): tool for tool in tools}
            for future in as_completed(futures):
                tool = futures[future]
                try:
                    tool_results = future.result()
                    _merge_scan_results(results, tool_results)
                    logger.info(f"✅ {tool} completed on {subdomain}")
                except Exception as e:
                    logger.error(f"❌ {tool} failed on {subdomain}: {e}")
        
        # ── Post-process: Deduplicate technologies ──────────────────────
        results["technologies"] = list(dict.fromkeys(
            t for t in results.get("technologies", []) if t and isinstance(t, str)
        ))
        results["httpx_tech"] = list(dict.fromkeys(
            t for t in results.get("httpx_tech", []) if t and isinstance(t, str)
        ))

        # ── Post-process: Ensure open_ports is always populated ─────────
        port_set = set(results.get("open_ports", []))
        for p in results.get("ports", []):
            if isinstance(p, dict) and p.get("port"):
                port_set.add(p["port"])
        results["open_ports"] = sorted(port_set)
        if results["open_ports"]:
            results["nmap"] = {"open_ports": results["open_ports"]}

        # ── Post-process: Separate real vulns from info findings ────────
        real_vulns = []
        info_findings = []
        for v in results.get("vulnerabilities", []):
            if isinstance(v, dict):
                sev = (v.get("severity") or "info").lower()
                if sev in ("critical", "high", "medium", "low"):
                    real_vulns.append(v)
                else:
                    info_findings.append(v)
            else:
                info_findings.append(v)
        results["vulnerabilities"] = real_vulns
        results["findings"] = info_findings
        results["total_real_vulnerabilities"] = len(real_vulns)
        results["total_findings"] = len(info_findings)

        # ── Aggregate CVEs from all vulns ───────────────────────────────
        all_cves = set(results.get("cves", []))
        for v in real_vulns:
            for c in v.get("cves", []):
                if c:
                    all_cves.add(c)
        results["cves"] = sorted(all_cves)
        results["total_cves"] = len(results["cves"])

        logger.info(
            f"📊 Final results for {subdomain}: "
            f"status={results.get('httpx_status_code')} | "
            f"vulns={len(real_vulns)} | findings={len(info_findings)} | "
            f"ports={len(results['open_ports'])} | "
            f"tech={len(results['httpx_tech'])} | "
            f"cves={len(results['cves'])} | "
            f"location={results.get('location', {}).get('city', 'N/A')}"
        )

        # ── Compute risk_analysis automatically (no Ollama needed) ──────
        results["risk_analysis"] = _compute_risk_score(results)

        return jsonify(results)
    except Exception as e:
        logger.error(f"Scan endpoint error: {e}", exc_info=True)
        return jsonify({"error": str(e), "status": "error"}), 500


@app.route('/api/scan/batch', methods=['POST'])
def scan_batch():
    """Execute batch scan on multiple subdomains"""
    data = request.get_json()
    subdomains = data.get('subdomains', [])
    tools = data.get('tools', ['nuclei'])
    
    logger.info(f"Batch scanning {len(subdomains)} subdomains")
    
    results = []
    for subdomain in subdomains:
        results.append({
            "subdomain": subdomain,
            "vulnerabilities": [],
            "ports": [],
            "scan_completed": True
        })
    
    return jsonify({
        "total_scanned": len(subdomains),
        "results": results
    })


@app.route('/api/discover/subdomains', methods=['POST'])
def discover_subdomains():
    """Discover subdomains using HexStrike AI-powered tools - UNIFIED DISCOVERY"""
    data = request.get_json()
    domain = data.get('domain', '')
    
    logger.info(f"🔍 HexStrike discovering subdomains for {domain}")
    
    all_subdomains = set()
    
    # Always start with the main domain
    all_subdomains.add(domain)
    
    try:
        # Run REAL subfinder with multiple sources for comprehensive discovery
        logger.info(f"🔍 Running subfinder on {domain}...")
        subfinder_result = _run_subfinder_aggressive(domain)
        discovered = subfinder_result.get('subdomains', [])
        logger.info(f"🎣 Subfinder found {len(discovered)} raw results")

        # Run amass passive alongside subfinder
        logger.info(f"🛰️  Running amass passive on {domain}...")
        amass_result = _run_amass_passive(domain)
        amass_discovered = amass_result.get('subdomains', [])
        logger.info(f"🧭 Amass found {len(amass_discovered)} raw results")

        # Merge subfinder + amass
        for sub in discovered + amass_discovered:
            if sub and sub.strip() and sub != domain:
                clean_sub = sub.strip()
                if clean_sub.endswith(domain) or clean_sub == domain:
                    all_subdomains.add(clean_sub)

        # Seed wordlist expansion with dnsx - NO httpx validation for discovery speed
        wordlist_path = "/app/tools/wordlists/common.txt"
        expansion_limit = 500  # Unified: moderate wordlist for balanced discovery
        logger.info(f"🔨 Unified mode: DNS bruteforce with {expansion_limit} candidates...")
        expansion = _expand_with_wordlist_dnsx_httpx(domain, wordlist_path, expansion_limit, validate_httpx=False)
        
        for sub in expansion:
            all_subdomains.add(sub)

        logger.info(
            "📈 Discovery summary: subfinder=%s amass=%s expansion=%s total_unique=%s",
            len(discovered),
            len(amass_discovered),
            len(expansion),
            len(all_subdomains)
        )

        # Add common prefixes as safety net
        logger.info("🔨 Adding common subdomains as fallback...")
        common_subs = ['www', 'mail', 'ftp', 'admin', 'test', 'dev', 'staging', 'api', 'cdn', 'blog']
        for prefix in common_subs:
            all_subdomains.add(f"{prefix}.{domain}")

        final_limit = 150  # Unified: reasonable limit for 3-level scanning
        final_subdomains = list(all_subdomains)[:final_limit]
        
        logger.info(f"🎯 Found {len(final_subdomains)} total domains for scanning")
        
        return jsonify({
            "domain": domain,
            "subdomains": final_subdomains,
            "total_found": len(final_subdomains),
            "discovery_completed": True,
            "discovery_method": "unified-comprehensive"
        })
        
    except Exception as e:
        logger.error(f"Subdomain discovery failed: {e}")
        return jsonify({
            "domain": domain,
            "subdomains": [domain],
            "total_found": 1,
            "discovery_completed": False,
            "error": str(e)
        })


@app.route('/api/intelligence/generate-command', methods=['POST'])
def generate_command():
    """Generate optimized command for a tool based on context and mode"""
    data = request.get_json()
    tool = data.get('tool', '')
    target = data.get('target', '')
    domain = data.get('domain', '')
    mode = data.get('mode', 'subfinder')
    context = data.get('context', {})
    
    logger.info(f"Generating command for {tool} on {target} (mode: {mode})")
    
    # Extract subdomain (remove protocol)
    subdomain = domain or target.replace('http://', '').replace('https://', '')
    
    # Mode-specific command generation with HexStrike intelligence
    command = _generate_tool_command(tool, target, subdomain, context)
    
    return jsonify({
        "tool": tool,
        "command": command,
        "mode": mode,
        "optimized": True
    })


def _generate_tool_command(tool, target, subdomain, context):
    """Internal function to generate optimized commands for ALL security tools - UNIFIED"""
    wordlist = _resolve_wordlist_path()
    if not wordlist:
        wordlist = "/usr/share/wordlists/dirb/common.txt"
    
    # UNIFIED MODE: Balanced commands combining best of both fast and aggressive scanning
    commands = {
        'httpx': f'echo {target} | httpx -silent -json -tls-probe -title -status-code -tech-detect -web-server -content-length -ip -cname -cdn -follow-redirects -timeout 15',
        'nuclei': f'nuclei -u {target} -severity critical,high,medium -silent -timeout 20 -rl 150',
        'whatweb': f'whatweb -q --aggression 2 {target}',
        'nmap': f'nmap -Pn -sV --top-ports 2000 --open -T4 --reason {subdomain}',
        'naabu': f'naabu -host {subdomain} -top-ports 2000 -rate 1000 -retries 2 -json',
        'tlsx': f'echo {subdomain} | tlsx -silent -json -timeout 10',
        'masscan': f'masscan {subdomain} -p1-5000 --rate=1000 --wait=3',
        'dig': f'dig {subdomain} ANY +noall +answer',
        'curl': f'curl -s -I -L -m 15 {target}',
        'wafw00f': f'wafw00f {target}',
        'sslyze': f'sslyze --regular {subdomain}',
        'nikto': f'nikto -h {target} -Tuning 123 -timeout 25 -maxtime 60',
        'ffuf': f'ffuf -u {target}/FUZZ -w {wordlist} -mc 200,204,301,302,307,401,403,405 -t 50 -timeout 5 -maxtime 120 -ac -of json -o /tmp/ffuf_{abs(hash(target))}.json',
        'dirsearch': f'dirsearch -u {target} -w {wordlist} -t 30 -q --timeout=10 --format=json --output=/tmp/dirsearch_{abs(hash(target))}.json',
        'wpscan': f'wpscan --url {target} --enumerate vp,u -t 20 --request-timeout 25 --no-banner',
        'testssl': f'testssl.sh --moderate --quiet {subdomain}',
        'sqlmap': f'sqlmap -u {target} --batch --level=2 --risk=1 --timeout=25 --time-sec=5',
        'xsstrike': f'xsstrike -u {target} --skip-dom --timeout 20',
        'arjun': f'arjun -u {target} --get --post -t 15 --max-time 30',
        'dalfox': f'dalfox url {target} --silence --timeout 25',
        'gobuster': f'gobuster dir -u {target} -w {wordlist} -t 40 -q --timeout 10s -z',
        'subfinder': f'subfinder -d {subdomain} -silent -all -recursive',
        'amass': f'amass enum -passive -d {subdomain} -timeout 10',
        'gau': f'echo {subdomain} | gau --threads 10 --subs',
        'waybackurls': f'echo {subdomain} | waybackurls',
        'host': f'host -a {subdomain}',
        'whois': f'whois {subdomain}',
        'sslscan': f'sslscan --no-failed {subdomain}',
        'joomscan': f'joomscan -u {target}',
        'droopescan': f'droopescan scan drupal -u {target}',
        'katana': f'katana -u {target} -d 2 -silent -jc'
    }
    
    # Return the command or a default
    return commands.get(tool, f'{tool} {target}')


# ── Protocol cache: avoid duplicate probes across parallel tool threads ───
_protocol_cache = {}  # subdomain -> "https://sub" or "http://sub"
_protocol_cache_lock = __import__('threading').Lock()

def _detect_target_url(subdomain: str) -> str:
    """Detect whether a subdomain supports HTTPS, fall back to HTTP.
    
    Reuses a thread-safe cache so the 443 probe only happens once per subdomain
    even when 8+ tools run in parallel.
    """
    if subdomain.startswith("http://") or subdomain.startswith("https://"):
        return subdomain

    with _protocol_cache_lock:
        cached = _protocol_cache.get(subdomain)
    if cached:
        return cached

    # Quick TLS probe: connect to port 443 with a short timeout
    import socket, ssl
    https_url = f"https://{subdomain}"
    http_url = f"http://{subdomain}"
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with socket.create_connection((subdomain, 443), timeout=4) as sock:
            with ctx.wrap_socket(sock, server_hostname=subdomain) as ssock:
                # TLS handshake succeeded → HTTPS is live
                ssock.close()
        chosen = https_url
        logger.debug(f"🔒 {subdomain}: HTTPS detected (port 443 open + TLS handshake OK)")
    except Exception:
        # 443 failed: try plain HTTP 80
        try:
            with socket.create_connection((subdomain, 80), timeout=4) as sock:
                sock.close()
            chosen = http_url
            logger.debug(f"🌐 {subdomain}: HTTP only (port 443 closed, port 80 open)")
        except Exception:
            # Neither port responds — default to HTTPS (many CDNs block raw socket but accept HTTP)
            chosen = https_url
            logger.debug(f"⚠️ {subdomain}: Neither 80/443 responded to socket — defaulting to HTTPS")

    with _protocol_cache_lock:
        _protocol_cache[subdomain] = chosen
    return chosen


def _execute_tool_real(tool: str, subdomain: str) -> dict:
    """Actually execute security tools and return real results"""
    target = _detect_target_url(subdomain)
    
    try:
        if tool == "httpx":
            return _run_httpx(subdomain, target)
        elif tool == "nuclei":
            return _run_nuclei(target)
        elif tool == "subfinder":
            return _run_subfinder_aggressive(subdomain)
        elif tool == "dnsx":
            return _run_dnsx([subdomain])
        elif tool == "nmap":
            return _run_nmap(subdomain)
        elif tool == "masscan":
            return _run_masscan(subdomain)
        elif tool == "naabu":
            return _run_naabu(subdomain)
        elif tool == "whatweb":
            return _run_whatweb(target)
        elif tool == "tlsx":
            return _run_tlsx(subdomain)
        elif tool == "ffuf":
            return _run_ffuf(target)
        elif tool == "dirsearch":
            return _run_dirsearch(target)
        elif tool == "nikto":
            return _run_nikto(target)
        elif tool == "testssl":
            return _run_testssl(subdomain)
        elif tool == "wafw00f":
            return _run_wafw00f(target)
        elif tool == "curl":
            return _run_curl_headers(target, subdomain)
        elif tool == "gobuster":
            return _run_gobuster(target)
        else:
            # For other tools, run generic command
            command = _generate_tool_command(tool, target, subdomain, {})
            # Unified timeout: 180s for heavy tools, 90s for others
            timeout_seconds = 180 if tool in ("sqlmap", "wpscan") else 90
            result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=timeout_seconds)
            return {
                "tool": tool,
                "output": result.stdout,
                "error": result.stderr,
                "returncode": result.returncode,
                "findings": _summarize_generic_output(tool, result.stdout),
                "raw_output": _truncate_output(result.stdout)
            }
    except Exception as e:
        logger.error(f"Tool {tool} execution failed: {e}")
        return {"tool": tool, "error": str(e)}


def _resolve_tool_path(tool_name: str) -> str:
    """Resolve tool path from /app/tools, fallback to system path."""
    preferred_system = f"/usr/local/bin/{tool_name}"
    if tool_name in ("naabu", "masscan") and os.path.exists(preferred_system):
        return preferred_system
    local_path = f"/app/tools/{tool_name}"
    if os.path.exists(local_path):
        return local_path
    return tool_name


def _resolve_wordlist_path() -> str:
    """Resolve a reasonable default wordlist for directory fuzzing."""
    candidates = [
        "/app/tools/wordlists/common.txt",
        "/usr/share/wordlists/dirb/common.txt",
        "/usr/share/wordlists/dirbuster/directory-list-2.3-medium.txt",
        "/usr/share/wordlists/dirb/big.txt"
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return ""


def _ensure_resolvers_file() -> str:
    """Create a resolvers file to avoid relying on container DNS."""
    resolvers_path = "/tmp/hexstrike_resolvers.txt"
    if not os.path.exists(resolvers_path):
        resolvers = [
            "1.1.1.1",
            "1.0.0.1",
            "8.8.8.8",
            "8.8.4.4",
            "9.9.9.9"
        ]
        with open(resolvers_path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(resolvers))
    return resolvers_path


def _truncate_output(output: str, limit: int = 8000) -> str:
    """Truncate raw output to keep stored payloads reasonable."""
    if not output:
        return ""
    return output if len(output) <= limit else output[:limit] + "\n...[truncated]"


def _run_httpx(subdomain: str, target: str) -> dict:
    """Run httpx for HTTP probe and tech detection"""
    try:
        httpx_path = _resolve_tool_path("httpx")
        # Use subdomain directly for httpx (not prefixed target) so httpx can probe both HTTP and HTTPS
        # INCREASED TIMEOUT: 20s per request, 60s subprocess timeout for slow domains
        cmd = (
            f"echo {subdomain} | {httpx_path} -silent -json -tls-probe -title -status-code "
            f"-tech-detect -web-server -content-length -ip -cname -cdn -follow-redirects -timeout 20"
        )
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        logger.debug(f"httpx command: {cmd}")
        logger.debug(f"httpx stdout length: {len(result.stdout) if result.stdout else 0}")

        if result.returncode == 0 and result.stdout.strip():
            records = []
            for line in result.stdout.strip().splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                    records.append(rec)
                    logger.debug(f"httpx parsed record with tech: {rec.get('tech')}")
                except json.JSONDecodeError as e:
                    logger.warning(f"httpx JSON decode error: {e} for line: {line[:100]}")
                    continue

            if records:
                # Use record with most data (redirects can produce multiple lines)
                # Merge tech from ALL records, but use the richest one for other fields
                httpx_data = records[0] if isinstance(records[0], dict) else {}
                all_tech = set()
                best_tls = {}
                for rec in records:
                    if isinstance(rec, dict):
                        rec_tech = rec.get("tech", []) or []
                        all_tech.update(rec_tech)
                        # Use TLS data from the record that has it
                        rec_tls = rec.get("tls", {})
                        if isinstance(rec_tls, dict) and rec_tls.get("subject_cn") and not best_tls.get("subject_cn"):
                            best_tls = rec_tls
                        # Use the record with the highest status code (actual final destination)
                        if rec.get("status_code", 0) >= 200 and rec.get("status_code", 0) < 400:
                            if httpx_data.get("status_code", 0) == 0 or rec != records[0]:
                                httpx_data = rec
                tls_data = best_tls if best_tls else (httpx_data.get("tls", {}) if isinstance(httpx_data.get("tls"), dict) else {})
                ip_addr = httpx_data.get("ip", "")
                fingerprint_data = tls_data.get("fingerprint_hash", {}) if isinstance(tls_data.get("fingerprint_hash"), dict) else {}
                # TLS is valid if probe_status is true OR if we have TLS data with a certificate
                has_valid_tls = tls_data.get("probe_status", False) or bool(tls_data.get("subject_cn"))
                tech_list = list(all_tech) if all_tech else (httpx_data.get("tech", []) or [])
                logger.info(f"httpx for {subdomain}: tech={tech_list} (from {len(records)} records), tls_version={tls_data.get('tls_version')}")
                
                # Extract TLS certificate dates - CRITICAL for SSL validity check
                tls_not_before = tls_data.get("not_before") or tls_data.get("notbefore") or ""
                tls_not_after = tls_data.get("not_after") or tls_data.get("notafter") or ""
                tls_subject_cn = tls_data.get("subject_cn") or tls_data.get("subject") or ""
                tls_issuer_cn = tls_data.get("issuer_cn") or tls_data.get("issuer") or ""
                
                logger.info(f"httpx TLS dates for {subdomain}: not_after={tls_not_after}, subject_cn={tls_subject_cn}")
                
                return {
                    "tool": "httpx",
                    "status_code": httpx_data.get("status_code", 0),
                    "content_length": httpx_data.get("content_length", 0),
                    "title": httpx_data.get("title", ""),
                    "webserver": httpx_data.get("webserver", ""),
                    "technologies": tech_list,
                    # Frontend expects these field names:
                    "httpx_a": [ip_addr] if ip_addr else [],  # IPs as array
                    "httpx_tech": tech_list,
                    "tls": has_valid_tls,  # True if probe_status is true or certificate exists
                    "httpx_tls_probe_status": has_valid_tls,  # Also set this field for frontend compatibility
                    "tls_details": tls_data,
                    # TLS Certificate fields for SubdomainDetailsSubfinder
                    "httpx_tls_host": tls_data.get("host", ""),
                    "httpx_tls_port": tls_data.get("port", ""),
                    "httpx_tls_version": tls_data.get("tls_version", tls_data.get("version", "")),
                    "httpx_tls_cipher": tls_data.get("cipher", ""),
                    "httpx_tls_subject_cn": tls_subject_cn,
                    "httpx_tls_issuer_cn": tls_issuer_cn,
                    "httpx_tls_not_before": tls_not_before,
                    "httpx_tls_not_after": tls_not_after,
                    "httpx_tls_fingerprint_hash": fingerprint_data if fingerprint_data else None,
                    "httpx_tls_wildcard_certificate": tls_data.get("wildcard_certificate", False),
                    "httpx_tls_subject_an": tls_data.get("subject_an", []),
                    "httpx_tls_issuer_org": tls_data.get("issuer_org", []),
                    "url": httpx_data.get("url", target),
                    "ip": httpx_data.get("ip"),
                    "cname": httpx_data.get("cname"),
                    "cdn": httpx_data.get("cdn", False),
                    "location": _get_ip_geolocation(httpx_data.get("ip")) if httpx_data.get("ip") else {},
                    "raw_output": _truncate_output(result.stdout)
                }
        
        # Fallback: basic HTTP check
        logger.warning(f"httpx returned no valid data for {subdomain}, using fallback")
        return _fallback_http_check(target)
        
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        # Tool not available or timed out, use fallback
        logger.warning(f"httpx execution failed/timeout for {subdomain}: {e}")
        return _fallback_http_check(target)


def _run_nuclei(target: str) -> dict:
    """Run nuclei for vulnerability scanning"""
    try:
        nuclei_path = _resolve_tool_path("nuclei")
        cmd = f"{nuclei_path} -u {target} -severity critical,high,medium,low -silent -timeout 15 -json"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        
        vulnerabilities = []
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().split('\n'):
                try:
                    vuln_data = json.loads(line)
                    cves = []
                    classification = vuln_data.get("info", {}).get("classification", {})
                    cve_list = classification.get("cve-id") or classification.get("cve")
                    if isinstance(cve_list, list):
                        cves.extend(cve_list)
                    elif isinstance(cve_list, str):
                        cves.append(cve_list)
                    for tag in vuln_data.get("info", {}).get("tags", []) or []:
                        if isinstance(tag, str) and tag.upper().startswith("CVE-"):
                            cves.append(tag.upper())
                    vulnerabilities.append({
                        "name": vuln_data.get("template-id", "Unknown Vulnerability"),
                        "severity": vuln_data.get("info", {}).get("severity", "unknown"),
                        "tool": "nuclei",
                        "description": vuln_data.get("info", {}).get("description", "Nuclei vulnerability detected"),
                        "matched_at": vuln_data.get("matched-at", target),
                        "cves": sorted(set(cves))
                    })
                except json.JSONDecodeError:
                    pass
        
        return {
            "tool": "nuclei",
            "vulnerabilities": vulnerabilities,
            "raw_output": _truncate_output(result.stdout)
        }
        
    except (subprocess.CalledProcessError, FileNotFoundError):
        # Nuclei not available - return empty
        return {
            "tool": "nuclei",
            "vulnerabilities": []
        }


def _run_subfinder_aggressive(domain: str) -> dict:
    """Run aggressive subfinder for comprehensive subdomain discovery"""
    try:
        # Use the subfinder tool from /app/tools/ directory
        subfinder_path = "/app/tools/subfinder"
        
        # Aggressive subfinder command with multiple sources and recursive discovery
        cmd = [
            subfinder_path, 
            "-d", domain,
            "-silent",
            "-all",
            "-recursive", 
            "-t", "50",  # 50 threads for fast discovery
            "-timeout", "60", # 60 second timeout
            "-max-time", "120"  # 2 minute max
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        
        subdomains = []
        if result.returncode == 0 and result.stdout.strip():
            raw_subs = [sub.strip() for sub in result.stdout.strip().split('\n') if sub.strip()]
            # Filter valid subdomains
            for sub in raw_subs:
                if sub and ('.' in sub) and (domain in sub):
                    subdomains.append(sub)
        
        # If no results, try basic mode
        if not subdomains:
            basic_cmd = [subfinder_path, "-d", domain, "-silent"]
            basic_result = subprocess.run(basic_cmd, capture_output=True, text=True, timeout=120)
            if basic_result.returncode == 0 and basic_result.stdout.strip():
                subdomains = [sub.strip() for sub in basic_result.stdout.strip().split('\n') if sub.strip()]
        
        return {
            "tool": "subfinder", 
            "subdomains": subdomains,
            "count": len(subdomains)
        }
        
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as e:
        logger.warning(f"Subfinder execution failed: {e}")
        # Do NOT generate fake common subdomains — return empty so discovery
        # relies on wordlist+dnsx expansion which actually verifies DNS resolution
        return {
            "tool": "subfinder",
            "subdomains": [],
            "count": 0
        }


def _run_amass_passive(domain: str) -> dict:
    """Run amass passive for subdomain discovery"""
    try:
        amass_path = _resolve_tool_path("amass")
        cmd = [amass_path, "enum", "-passive", "-d", domain, "-timeout", "5"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)

        subdomains = []
        if result.returncode == 0 and result.stdout.strip():
            subdomains = [sub.strip() for sub in result.stdout.strip().split('\n') if sub.strip()]

        return {
            "tool": "amass",
            "subdomains": subdomains,
            "count": len(subdomains)
        }
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as e:
        logger.warning(f"Amass execution failed: {e}")
        return {
            "tool": "amass",
            "subdomains": [],
            "count": 0
        }


def _run_dnsx(subdomains: list) -> dict:
    """Resolve subdomains with dnsx - returns complete DNS data for frontend"""
    try:
        dnsx_path = "/app/tools/dnsx"
        input_data = "\n".join(subdomains)
        resolvers_file = _ensure_resolvers_file()
        # Use -json for structured output with all DNS data
        cmd = [dnsx_path, "-silent", "-a", "-resp", "-json", "-r", resolvers_file, "-retry", "2", "-t", "100"]
        result = subprocess.run(cmd, input=input_data, capture_output=True, text=True, timeout=60)

        resolved_ips = []
        dnsx_host = ""
        dnsx_all = []
        dnsx_resolver = []
        dnsx_ttl = None
        dnsx_status_code = ""
        dnsx_timestamp = ""
        dnsx_raw_resp = None  # Store first response for structured data
        resolved_hosts = []   # Hostnames that actually resolved (for wordlist expansion)
        
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().split('\n'):
                try:
                    data = json.loads(line)
                    # Store first response as raw response for structured fields
                    if dnsx_raw_resp is None:
                        dnsx_raw_resp = data
                    
                    host_name = data.get("host", "")
                    dnsx_host = host_name
                    # Track which hostnames actually resolved
                    if host_name:
                        a_records = data.get("a", [])
                        if isinstance(a_records, list) and a_records:
                            resolved_ips.extend(a_records)
                            resolved_hosts.append(host_name)
                        elif data.get("status_code") == "NOERROR":
                            resolved_hosts.append(host_name)
                    # Extract all DNS data
                    if "resolver" in data:
                        # data["resolver"] is already a list, don't wrap it again
                        dnsx_resolver = data["resolver"] if isinstance(data["resolver"], list) else [data["resolver"]]
                    if "status_code" in data:
                        dnsx_status_code = data["status_code"]
                    if "ttl" in data:
                        dnsx_ttl = data["ttl"]
                    if "timestamp" in data:
                        dnsx_timestamp = data["timestamp"]
                    # Store raw DNS response
                    dnsx_all.append(line)
                except json.JSONDecodeError:
                    # If not JSON, try parsing plain text
                    parts = line.split()
                    if len(parts) >= 2:
                        host = parts[0].strip()
                        dnsx_host = host
                        # Extract IPs from brackets [ip]
                        ips = re.findall(r'\[(\d+\.\d+\.\d+\.\d+)\]', line)
                        if ips:
                            resolved_ips.extend(ips)
                            resolved_hosts.append(host)
                        dnsx_all.append(line)

        # Return data in format frontend expects
        return {
            "tool": "dnsx",
            "resolved": list(set(resolved_ips)),
            "resolved_hosts": list(dict.fromkeys(resolved_hosts)),  # Unique hostnames, order preserved
            "count": len(set(resolved_ips)),
            # Frontend expects these field names:
            "dnsx_a": list(set(resolved_ips)),  # A records (IPs)
            "dnsx_host": dnsx_host or (subdomains[0] if subdomains else ""),
            "dnsx_status_code": dnsx_status_code,
            "dnsx_ttl": dnsx_ttl,
            "dnsx_resolver": dnsx_resolver,
            "dnsx_timestamp": dnsx_timestamp,
            "dnsx_raw_resp": dnsx_raw_resp,  # Structured DNS response for Query ID, Rcode, etc.
            "dnsx_all": dnsx_all[:10]  # Limit to first 10 lines
        }
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as e:
        logger.warning(f"dnsx execution failed: {e}")
        return {
            "tool": "dnsx",
            "resolved": [],
            "resolved_hosts": [],
            "count": 0,
            "dnsx_a": [],
            "dnsx_host": subdomains[0] if subdomains else "",
            "dnsx_status_code": "",
            "dnsx_ttl": None,
            "dnsx_resolver": [],
            "dnsx_timestamp": "",
            "dnsx_raw_resp": None,
            "dnsx_all": []
        }


def _resolve_ips(subdomain: str) -> list:
    """Resolve subdomain to IPv4 addresses using socket, fallback to dnsx output parsing."""
    ips = []
    try:
        infos = socket.getaddrinfo(subdomain, None, socket.AF_INET)
        ips = sorted({info[4][0] for info in infos if info and info[4]})
    except Exception:
        ips = []

    if ips:
        return ips

    try:
        dnsx_path = _resolve_tool_path("dnsx")
        resolvers_file = _ensure_resolvers_file()
        result = subprocess.run(
            [dnsx_path, "-silent", "-a", "-resp", "-r", resolvers_file, "-retry", "2", "-t", "100"],
            input=subdomain,
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().splitlines():
                matches = re.findall(r"\[(\d+\.\d+\.\d+\.\d+)\]", line)
                for match in matches:
                    ips.append(match)
    except Exception:
        return []

    return sorted(set(ips))


def _expand_with_wordlist_dnsx_httpx(domain: str, wordlist_path: str, limit: int, validate_httpx: bool) -> list:
    """Expand subdomains using wordlist + dnsx — returns RESOLVED HOSTNAMES (not IPs)"""
    try:
        if not os.path.exists(wordlist_path):
            logger.warning(f"Wordlist not found: {wordlist_path}")
            return []

        candidates = []
        with open(wordlist_path, "r", encoding="utf-8", errors="ignore") as handle:
            for line in handle:
                prefix = line.strip()
                if not prefix or prefix.startswith("#"):
                    continue
                candidates.append(f"{prefix}.{domain}")
                if len(candidates) >= limit:
                    break

        if not candidates:
            return []

        # Pipe all candidates into dnsx and get back resolved HOSTNAMES
        dnsx_result = _run_dnsx(candidates)
        # The resolved_hosts field contains hostnames that resolved (not IPs)
        resolved_hosts = dnsx_result.get("resolved_hosts", [])
        
        if not resolved_hosts:
            # Fallback: if resolved_hosts is empty, try pairing candidates with resolved IPs
            resolved_ips = dnsx_result.get("resolved", [])
            if resolved_ips:
                # dnsx returned IPs but not hostnames — re-derive from raw output
                for raw_line in dnsx_result.get("dnsx_all", []):
                    if isinstance(raw_line, str):
                        # Raw output format: "host.domain.com [1.2.3.4]"
                        host_match = re.match(r'^([\w.-]+)', raw_line)
                        if host_match:
                            h = host_match.group(1).strip()
                            if h.endswith(domain):
                                resolved_hosts.append(h)
            # Last resort: use any hosts that appear in dnsx_a
            if not resolved_hosts and dnsx_result.get("dnsx_host"):
                resolved_hosts = [dnsx_result["dnsx_host"]]

        logger.info(f"Wordlist expansion: {len(candidates)} candidates → {len(resolved_hosts)} resolved")
        
        if not validate_httpx:
            return resolved_hosts[:limit]

        # Optional httpx probe to filter alive targets
        alive = []
        for host in resolved_hosts[:limit]:
            target = _detect_target_url(host)
            httpx_result = _run_httpx(host, target)
            if httpx_result.get("status_code", 0) > 0:
                alive.append(host)

        return alive
    except Exception as e:
        logger.warning(f"Wordlist expansion failed: {e}")
        return []


def _summarize_generic_output(tool: str, output: str) -> list:
    """Parse tool output and convert findings to vulnerabilities."""
    if not output or not output.strip():
        return []
    
    vulnerabilities = []
    lines = output.strip().split('\n')
    
    # Tool-specific parsing
    if tool == "gobuster":
        # Parse gobuster directory bruteforce results
        for line in lines:
            if "Status:" in line or "(Status:" in line:
                # Example: /admin (Status: 301)
                path_match = re.search(r'^(/[^\s]*)', line)
                status_match = re.search(r'Status:\s*(\d+)', line)
                if path_match and status_match:
                    path = path_match.group(1)
                    status = int(status_match.group(1))
                    if status in [200, 204, 301, 302, 307, 401, 403]:
                        severity = "medium" if status in [401, 403] else "low"
                        vulnerabilities.append({
                            "name": f"Directory Found ({status})",
                            "severity": severity,
                            "tool": "gobuster",
                            "description": f"Discovered path: {path} (HTTP {status})",
                            "cves": []
                        })
    
    elif tool == "nikto":
        # Parse nikto vulnerability findings
        for line in lines:
            if "+ " in line and any(keyword in line.lower() for keyword in ["server", "vuln", "version", "disclosure", "header", "file", "directory"]):
                # Nikto findings start with "+ "
                line_clean = line.strip("+ ").strip()
                if len(line_clean) > 10:  # Valid finding
                    severity = "high" if any(risk in line.lower() for risk in ["vuln", "exploit", "injection"]) else "medium" if any(risk in line.lower() for risk in ["disclosure", "version"]) else "low"
                    # Extract CVE if present
                    cves = re.findall(r'CVE-\d{4}-\d{4,7}', line, re.IGNORECASE)
                    vulnerabilities.append({
                        "name": "Nikto Finding",
                        "severity": severity,
                        "tool": "nikto",
                        "description": line_clean[:200],
                        "cves": [cve.upper() for cve in cves]
                    })
    
    elif tool == "testssl":
        # Parse testssl.sh SSL/TLS findings
        for line in lines:
            # Look for vulnerability indicators
            if any(vuln in line.lower() for vuln in ["vulnerable", "weak", "insecure", "deprecated", "not ok", "medium", "high"]):
                if "NOT vulnerable" not in line and "not affected" not in line.lower():
                    severity = "high" if "vulnerable" in line.lower() else "medium" if "weak" in line.lower() else "low"
                    # Extract CVEs
                    cves = re.findall(r'CVE-\d{4}-\d{4,7}', line, re.IGNORECASE)
                    vulnerabilities.append({
                        "name": "SSL/TLS Issue",
                        "severity": severity,
                        "tool": "testssl",
                        "description": line.strip()[:200],
                        "cves": [cve.upper() for cve in cves]
                    })
    
    elif tool == "wpscan":
        # Parse WPScan WordPress vulnerability findings
        for line in lines:
            # Look for vulnerabilities
            if "Title:" in line or "[!]" in line:
                line_clean = line.strip("[!]").strip()
                if len(line_clean) > 10:
                    severity = "high" if any(risk in line.lower() for risk in ["sqli", "xss", "rce", "upload"]) else "medium"
                    cves = re.findall(r'CVE-\d{4}-\d{4,7}', line, re.IGNORECASE)
                    vulnerabilities.append({
                        "name": "WordPress Vulnerability",
                        "severity": severity,
                        "tool": "wpscan",
                        "description": line_clean[:200],
                        "cves": [cve.upper() for cve in cves]
                    })
    
    elif tool == "sqlmap":
        # Parse sqlmap SQL injection findings
        for line in lines:
            if any(finding in line.lower() for finding in ["vulnerable", "injection", "sqlmap identified", "parameter", "payload"]):
                if "appears to be" in line.lower() or "identified" in line.lower():
                    vulnerabilities.append({
                        "name": "SQL Injection Point",
                        "severity": "critical",
                        "tool": "sqlmap",
                        "description": line.strip()[:200],
                        "cves": []
                    })
    
    elif tool in ["waybackurls", "gau"]:
        # Count URLs found
        url_count = len([l for l in lines if l.strip().startswith('http')])
        if url_count > 0:
            vulnerabilities.append({
                "name": "Historical URLs Discovered",
                "severity": "info",
                "tool": tool,
                "description": f"Found {url_count} historical URLs from web archives",
                "cves": []
            })
    
    # If no specific parsing matched but output exists, create generic finding
    if not vulnerabilities and len(output.strip()) > 20:
        vulnerabilities.append({
            "name": f"{tool.upper()} Findings",
            "severity": "info",
            "tool": tool,
            "description": "Tool produced output; review raw output for details."
        })
    
    return vulnerabilities


def _run_nmap(subdomain: str) -> dict:
    """Run nmap for port scanning with service/version detection and technology extraction"""
    try:
        nmap_path = _resolve_tool_path("nmap")
        # -sV for version detection, --top-ports 1000 (good coverage, faster than 2000)
        # Drop -sC (slow script engine) — nuclei handles vulnerability scripts
        cmd = f"{nmap_path} -Pn -sV --top-ports 1000 --open -T4 --reason --max-retries 2 --host-timeout 80s {subdomain}"
        timeout_seconds = 90
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout_seconds)

        ports = []
        technologies = []
        ttl = None
        os_guess = ""

        if result.returncode == 0 and result.stdout:
            for line in result.stdout.split('\n'):
                # Extract TTL
                if "ttl" in line.lower() and ttl is None:
                    ttl_match = re.search(r"ttl\s*(\d+)", line, re.IGNORECASE)
                    if ttl_match:
                        ttl = int(ttl_match.group(1))

                # Extract OS guess from script output
                if "OS details:" in line or "Running:" in line:
                    os_val = line.split(":", 1)[-1].strip()
                    if os_val:
                        os_guess = os_val
                        technologies.append(os_val)

                # Parse open port lines:  PORT/PROTO STATE SERVICE VERSION
                if '/tcp' in line and 'open' in line:
                    parts = line.strip().split()
                    if len(parts) >= 3:
                        port_info = parts[0].split('/')
                        if len(port_info) >= 2 and port_info[0].isdigit():
                            service = parts[2] if len(parts) > 2 else "unknown"
                            version = " ".join(parts[3:]) if len(parts) > 3 else ""
                            port_num = int(port_info[0])
                            ports.append({
                                "port": port_num,
                                "protocol": port_info[1],
                                "state": "open",
                                "service": service,
                                "version": version
                            })
                            # Extract technology from service banner
                            if version:
                                technologies.append(f"{service}/{version}".strip())
                            elif service and service != "unknown":
                                technologies.append(service)

                # Parse UDP open ports too
                if '/udp' in line and 'open' in line:
                    parts = line.strip().split()
                    if len(parts) >= 3:
                        port_info = parts[0].split('/')
                        if len(port_info) >= 2 and port_info[0].isdigit():
                            service = parts[2] if len(parts) > 2 else "unknown"
                            version = " ".join(parts[3:]) if len(parts) > 3 else ""
                            ports.append({
                                "port": int(port_info[0]),
                                "protocol": "udp",
                                "state": "open",
                                "service": service,
                                "version": version
                            })

        # Deduplicate technologies
        technologies = list(dict.fromkeys(t for t in technologies if t and t != "unknown"))
        logger.info(f"nmap for {subdomain}: {len(ports)} ports, {len(technologies)} techs")

        return {
            "tool": "nmap",
            "ports": ports,
            "technologies": technologies,
            "ttl": ttl,
            "os_guess": os_guess,
            "raw_output": _truncate_output(result.stdout)
        }

    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        logger.warning(f"Nmap execution failed: {e}")
        return {
            "tool": "nmap",
            "ports": [],
            "technologies": []
        }


def _run_masscan(subdomain: str) -> dict:
    """Run masscan for fast port discovery - UNIFIED"""
    try:
        masscan_path = _resolve_tool_path("masscan")
        ips = _resolve_ips(subdomain)
        if not ips:
            return {"tool": "masscan", "ports": []}
        # UNIFIED: Balanced port coverage with moderate rate
        port_list = "1-5000,8000,8080,8443,9000"
        rate = 1000
        ports = []
        raw_chunks = []
        for ip in ips:
            cmd = f"{masscan_path} {ip} -p{port_list} --rate={rate} --wait=3"
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=150)
            raw_chunks.append(result.stdout)

            if result.returncode == 0 and result.stdout.strip():
                for line in result.stdout.splitlines():
                    if "Discovered open port" in line:
                        parts = line.strip().split()
                        # Example: Discovered open port 80/tcp on 1.2.3.4
                        try:
                            port_proto = parts[3]
                            port, proto = port_proto.split("/")
                            ports.append({
                                "port": int(port),
                                "protocol": proto,
                                "state": "open",
                                "service": "unknown"
                            })
                        except (IndexError, ValueError):
                            continue

        return {
            "tool": "masscan",
            "ports": ports,
            "raw_output": _truncate_output("\n".join(raw_chunks))
        }
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {
            "tool": "masscan",
            "ports": []
        }


def _run_naabu(subdomain: str) -> dict:
    """Run naabu for fast TCP port discovery"""
    try:
        naabu_path = _resolve_tool_path("naabu")
        # Run naabu directly against subdomain — it handles DNS resolution internally
        cmd = f"{naabu_path} -host {subdomain} -top-ports 1000 -rate 1000 -retries 2 -json -silent"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=90)

        ports = []
        seen_ports = set()
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    port = data.get("port")
                    if isinstance(port, int) and port not in seen_ports:
                        seen_ports.add(port)
                        ports.append({
                            "port": port,
                            "protocol": data.get("protocol", "tcp"),
                            "state": "open",
                            "service": "unknown"
                        })
                except json.JSONDecodeError:
                    # Plain text fallback: "host:port"
                    if ":" in line:
                        try:
                            port_str = line.split(":")[-1].strip()
                            if port_str.isdigit():
                                p = int(port_str)
                                if p not in seen_ports:
                                    seen_ports.add(p)
                                    ports.append({"port": p, "protocol": "tcp", "state": "open", "service": "unknown"})
                        except Exception:
                            continue

        logger.info(f"naabu for {subdomain}: {len(ports)} open ports")
        return {
            "tool": "naabu",
            "ports": ports,
            "raw_output": _truncate_output(result.stdout)
        }
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        logger.warning(f"Naabu execution failed: {e}")
        return {
            "tool": "naabu",
            "ports": []
        }


def _run_tlsx(subdomain: str) -> dict:
    """Run tlsx for comprehensive TLS/SSL certificate details — extracts ALL fields frontend needs"""
    try:
        tlsx_path = _resolve_tool_path("tlsx")
        # Request maximum certificate detail: SAN, fingerprints, cipher, version
        cmd = (
            f"echo {subdomain} | {tlsx_path} -silent -json "
            f"-resp-only -tls-version -cipher "
            f"-hash md5,sha1,sha256 "
            f"-subject-cn -subject-an -issuer-cn -issuer-org "
            f"-not-before -not-after "
            f"-wildcard-cert -timeout 15"
        )
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=45)

        tls_data = {}
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    if isinstance(record, dict):
                        tls_data = record
                        break
                except json.JSONDecodeError:
                    continue

        if not tls_data:
            # Fallback: try minimal tlsx invocation
            cmd_fallback = f"echo {subdomain} | {tlsx_path} -silent -json -timeout 15"
            result2 = subprocess.run(cmd_fallback, shell=True, capture_output=True, text=True, timeout=30)
            if result2.returncode == 0 and result2.stdout.strip():
                for line in result2.stdout.strip().splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                        if isinstance(record, dict):
                            tls_data = record
                            break
                    except json.JSONDecodeError:
                        continue

        # Pre-extract ALL fields so merge can use them directly
        fingerprint = tls_data.get("fingerprint_hash", {}) if isinstance(tls_data.get("fingerprint_hash"), dict) else {}
        logger.info(
            f"tlsx for {subdomain}: version={tls_data.get('tls_version')}, "
            f"CN={tls_data.get('subject_cn')}, cipher={tls_data.get('cipher')}"
        )

        return {
            "tool": "tlsx",
            "tls": tls_data,
            # Pre-extracted fields matching frontend field names
            "httpx_tls_host": tls_data.get("host", subdomain),
            "httpx_tls_port": tls_data.get("port", "443"),
            "httpx_tls_version": tls_data.get("tls_version") or tls_data.get("version", ""),
            "httpx_tls_cipher": tls_data.get("cipher", ""),
            "httpx_tls_subject_cn": tls_data.get("subject_cn") or tls_data.get("subject", ""),
            "httpx_tls_subject_an": tls_data.get("subject_an", []),
            "httpx_tls_issuer_cn": tls_data.get("issuer_cn") or tls_data.get("issuer", ""),
            "httpx_tls_issuer_org": tls_data.get("issuer_org") or tls_data.get("issuer_organization", []),
            "httpx_tls_not_before": tls_data.get("not_before") or tls_data.get("notbefore", ""),
            "httpx_tls_not_after": tls_data.get("not_after") or tls_data.get("notafter", ""),
            "httpx_tls_fingerprint_hash": fingerprint if fingerprint else None,
            "httpx_tls_wildcard_certificate": tls_data.get("wildcard_certificate", False),
            "httpx_tls_probe_status": True if tls_data else False,
            "raw_output": _truncate_output(result.stdout)
        }
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        logger.warning(f"tlsx execution failed: {e}")
        return {
            "tool": "tlsx",
            "tls": {}
        }


def _run_ffuf(target: str) -> dict:
    """Run ffuf with JSON output — scans HTTPS first, falls back to HTTP"""
    logger.info(f"🔍 Starting FFUF scan for {target}")
    try:
        ffuf_path = _resolve_tool_path("ffuf")
        wordlist = _resolve_wordlist_path()
        logger.info(f"FFUF config: binary={ffuf_path}, wordlist={wordlist}")
        
        if not wordlist:
            logger.error("❌ FFUF: Wordlist not found!")
            return {"tool": "ffuf", "results": [], "error": "wordlist not found"}

        # Build ordered URL list: primary target first, then the other protocol
        urls_to_try = [target]
        if target.startswith("https://"):
            urls_to_try.append(target.replace("https://", "http://", 1))
        elif target.startswith("http://"):
            urls_to_try.append(target.replace("http://", "https://", 1))

        results = []
        for url in urls_to_try:
            output_file = f"/tmp/ffuf_{abs(hash(url))}.json"
            # -t 30 (not 50) to reduce chance of timeout, -timeout 8, -ac for auto-calibrate
            cmd = (
                f"{ffuf_path} -u {url}/FUZZ -w {wordlist} -of json -o {output_file} "
                f"-mc 200,204,301,302,307,401,403,405 -t 30 -timeout 8 -ac -s"
            )
            logger.info(f"FFUF command: {cmd}")
            
            try:
                proc_result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=90)
                logger.info(f"FFUF exit code: {proc_result.returncode} for {url}")
                if proc_result.stderr:
                    logger.debug(f"FFUF stderr: {proc_result.stderr[:300]}")
            except subprocess.TimeoutExpired:
                logger.warning(f"⏳ FFUF timeout for {url}, trying next protocol...")
                # Clean up output file if partially written
                try:
                    if os.path.exists(output_file):
                        os.remove(output_file)
                except OSError:
                    pass
                continue

            if os.path.exists(output_file):
                logger.info(f"✅ FFUF output file exists: {output_file}")
                try:
                    with open(output_file, "r", encoding="utf-8", errors="ignore") as handle:
                        data = json.load(handle)
                        raw_results = data.get("results", []) or []
                        logger.info(f"FFUF found {len(raw_results)} raw results for {url}")
                        
                        for item in raw_results:
                            results.append({
                                "url": item.get("url", ""),
                                "status": item.get("status", 0),
                                "length": item.get("length", 0),
                                "words": item.get("words", 0),
                                "lines": item.get("lines", 0),
                                "path": (item.get("url", "").split("/", 3)[-1] if "/" in item.get("url", "") else item.get("input", {}).get("FUZZ", ""))
                            })
                except json.JSONDecodeError as e:
                    logger.error(f"❌ FFUF JSON parse error: {e}")
                except Exception as e:
                    logger.error(f"❌ FFUF file read error: {e}")
                
                try:
                    os.remove(output_file)
                    logger.debug("Cleaned up FFUF output file")
                except OSError:
                    pass
            else:
                logger.warning(f"⚠️ FFUF output file not created for {url}")

            # If we found results on the first protocol, don't re-scan the other
            if results:
                break

        final_result = {
            "tool": "ffuf",
            "results": results,
            "count": len(results)
        }
        logger.info(f"✅ FFUF scan complete for {target}: {len(results)} directories found")
        return final_result
        
    except Exception as e:
        logger.error(f"❌ FFUF unexpected error for {target}: {e}")
        return {"tool": "ffuf", "results": [], "error": str(e)}


def _run_dirsearch(target: str) -> dict:
    """Run dirsearch with JSON output and parse results"""
    try:
        dirsearch_path = _resolve_tool_path("dirsearch")
        wordlist = _resolve_wordlist_path()
        if not wordlist:
            return {"tool": "dirsearch", "results": [], "error": "wordlist not found"}

        output_file = f"/tmp/dirsearch_{abs(hash(target))}.json"
        cmd = (
            f"{dirsearch_path} -u {target} -w {wordlist} -t 30 --timeout=10 "
            f"--format=json --output={output_file} -q"
        )
        subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=180)

        results = []
        if os.path.exists(output_file):
            with open(output_file, "r", encoding="utf-8", errors="ignore") as handle:
                data = json.load(handle)
                for item in data.get("results", []) or []:
                    results.append({
                        "url": item.get("url"),
                        "status": item.get("status"),
                        "length": item.get("length"),
                        "redirect": item.get("redirect")
                    })
            try:
                os.remove(output_file)
            except OSError:
                pass

        return {
            "tool": "dirsearch",
            "results": results
        }
    except Exception as e:
        return {
            "tool": "dirsearch",
            "results": [],
            "error": str(e)
        }


def _run_whatweb(target: str) -> dict:
    """Run whatweb for comprehensive technology detection with JSON + text fallback"""
    try:
        whatweb_path = _resolve_tool_path("whatweb")
        # Aggression 3 for deep fingerprinting; JSON output for structured parsing
        cmd = f"{whatweb_path} --no-errors -a 3 --log-json=- {target}"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)

        technologies = []
        plugins = {}

        if result.returncode == 0 and result.stdout.strip():
            # Try JSON parsing first (--log-json=- writes JSON array to stdout)
            parsed_json = False
            try:
                records = json.loads(result.stdout.strip())
                if isinstance(records, list):
                    for rec in records:
                        if not isinstance(rec, dict):
                            continue
                        rec_plugins = rec.get("plugins", {})
                        for plugin_name, plugin_data in rec_plugins.items():
                            if plugin_name in ("IP", "Country", "UncommonHeaders", "Strict-Transport-Security"):
                                continue
                            if not isinstance(plugin_data, dict):
                                plugin_data = {}
                            plugins[plugin_name] = plugin_data
                            version_list = plugin_data.get("version", [])
                            if isinstance(version_list, list) and version_list:
                                technologies.append(f"{plugin_name} {version_list[0]}")
                            else:
                                technologies.append(plugin_name)
                    parsed_json = True
            except (json.JSONDecodeError, TypeError):
                pass

            # Fallback: parse WhatWeb plain-text output
            # Format: http://example.com [200 OK] Apache[2.4.41], PHP[7.4], HTML5, Title[Example]
            if not parsed_json:
                output = result.stdout.strip()
                # Extract all PluginName[version] pairs
                matches = re.findall(r'([A-Za-z][A-Za-z0-9_./-]*?)\[([^\]]*)\]', output)
                for name, value in matches:
                    if name in ("Country", "IP"):
                        continue
                    plugins[name] = {"string": [value]} if value else {}
                    if value and value != name:
                        technologies.append(f"{name} {value}")
                    else:
                        technologies.append(name)
                # Also extract bare names (no brackets) like HTML5
                bare = re.findall(r',\s*([A-Za-z][A-Za-z0-9_.-]+)(?=\s*,|\s*$)', output)
                for name in bare:
                    if name not in plugins and name not in ("OK", "Redirect"):
                        technologies.append(name)
                        plugins[name] = {}

        # Deduplicate while preserving order
        technologies = list(dict.fromkeys(t for t in technologies if t and len(t) > 1))
        logger.info(f"whatweb for {target}: {len(technologies)} techs, {len(plugins)} plugins")

        return {
            "tool": "whatweb",
            "technologies": technologies,
            "plugins": plugins,
            "raw_output": _truncate_output(result.stdout)
        }

    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        logger.warning(f"WhatWeb execution failed: {e}")
        return {
            "tool": "whatweb",
            "technologies": [],
            "plugins": {}
        }


def _fallback_http_check(target: str) -> dict:
    """Fallback HTTP check when httpx is not available — extracts title, server, technologies"""
    import urllib.request
    import urllib.error

    subdomain = target.replace('http://', '').replace('https://', '').split('/')[0]

    # Resolve IPs
    try:
        ip_addresses = socket.gethostbyname_ex(subdomain)[2]
    except Exception:
        ip_addresses = []

    for protocol in ['https', 'http']:
        try:
            test_url = f"{protocol}://{subdomain}"
            req = urllib.request.Request(test_url, headers={'User-Agent': 'HexStrike-Scanner/1.0'})
            with urllib.request.urlopen(req, timeout=10) as response:
                body = ""
                try:
                    body = response.read(65536).decode("utf-8", errors="ignore")
                except Exception:
                    pass

                # Extract title from HTML
                title = ""
                title_match = re.search(r'<title[^>]*>([^<]+)</title>', body, re.IGNORECASE)
                if title_match:
                    title = title_match.group(1).strip()

                # Extract technologies from headers
                technologies = []
                server = response.headers.get('Server', '')
                if server:
                    technologies.append(server)
                powered_by = response.headers.get('X-Powered-By', '')
                if powered_by:
                    technologies.append(powered_by)

                location_data = {}
                if ip_addresses:
                    location_data = _get_ip_geolocation(ip_addresses[0])

                return {
                    "tool": "httpx",
                    "status_code": response.status,
                    "content_length": len(body),
                    "title": title or subdomain,
                    "webserver": server,
                    "technologies": technologies,
                    "httpx_a": ip_addresses,
                    "httpx_tech": technologies,
                    "tls": protocol == 'https',
                    "httpx_tls_probe_status": protocol == 'https',
                    "url": test_url,
                    "ip": ip_addresses[0] if ip_addresses else "",
                    "location": location_data
                }
        except Exception as e:
            logger.debug(f"Fallback {protocol.upper()} check failed for {subdomain}: {e}")
            continue

    return {
        "tool": "httpx",
        "status_code": 0,
        "content_length": 0,
        "title": "Connection Failed",
        "webserver": "",
        "technologies": [],
        "httpx_a": ip_addresses or [],
        "httpx_tech": [],
        "tls": False,
        "httpx_tls_probe_status": False,
        "url": target,
        "ip": ip_addresses[0] if ip_addresses else "",
        "location": _get_ip_geolocation(ip_addresses[0]) if ip_addresses else {}
    }


# ──────────────────────────────────────────────────────────────────────
# Dedicated tool runners for enriched data extraction
# ──────────────────────────────────────────────────────────────────────

def _run_nikto(target: str) -> dict:
    """Run nikto for web vulnerability scanning with CVE extraction"""
    try:
        nikto_path = _resolve_tool_path("nikto")
        json_file = f"/tmp/nikto_{abs(hash(target))}.json"
        cmd = f"{nikto_path} -h {target} -Tuning 123456789 -timeout 20 -maxtime 90 -nointeractive -Format json -output {json_file}"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)

        vulnerabilities = []
        technologies = []

        # Try JSON output first
        if os.path.exists(json_file):
            try:
                with open(json_file, "r", encoding="utf-8", errors="ignore") as handle:
                    data = json.load(handle)
                    for vuln in (data.get("vulnerabilities", []) or []):
                        msg = vuln.get("msg", "") or vuln.get("description", "")
                        cves = re.findall(r'CVE-\d{4}-\d{4,7}', str(vuln), re.IGNORECASE)
                        vulnerabilities.append({
                            "name": f"Nikto: {msg[:80]}",
                            "severity": "medium",
                            "tool": "nikto",
                            "description": msg[:300],
                            "matched_at": target,
                            "cves": sorted(set(c.upper() for c in cves))
                        })
                os.remove(json_file)
            except Exception:
                pass

        # Fallback: parse text output
        if not vulnerabilities and result.stdout:
            for line in result.stdout.split('\n'):
                line = line.strip()
                if not line.startswith("+") or len(line) < 8:
                    continue
                content = line.lstrip("+ ").strip()
                if not content or content.startswith("-") or "items checked" in content.lower():
                    continue

                # Extract server info as technology
                if "Server:" in content:
                    server = content.split("Server:")[-1].strip()
                    if server:
                        technologies.append(server)
                    continue

                severity = "info"
                if any(k in content.lower() for k in ["vulnerability", "exploit", "injection", "rce", "shell", "backdoor"]):
                    severity = "high"
                elif any(k in content.lower() for k in ["disclosure", "version", "outdated", "header", "missing", "x-frame"]):
                    severity = "medium"
                elif any(k in content.lower() for k in ["found", "directory", "file", "backup", "index"]):
                    severity = "low"

                cves = re.findall(r'CVE-\d{4}-\d{4,7}', content, re.IGNORECASE)
                osvdb = re.findall(r'OSVDB-\d+', content, re.IGNORECASE)

                if severity != "info" or cves or osvdb:
                    vulnerabilities.append({
                        "name": f"Nikto: {content[:80]}",
                        "severity": severity,
                        "tool": "nikto",
                        "description": content[:300],
                        "matched_at": target,
                        "cves": sorted(set(c.upper() for c in cves))
                    })

        logger.info(f"nikto for {target}: {len(vulnerabilities)} findings, {len(technologies)} techs")
        return {
            "tool": "nikto",
            "vulnerabilities": vulnerabilities,
            "technologies": technologies,
            "raw_output": _truncate_output(result.stdout)
        }
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        logger.warning(f"Nikto execution failed: {e}")
        return {"tool": "nikto", "vulnerabilities": [], "technologies": []}


def _run_testssl(subdomain: str) -> dict:
    """Run testssl.sh for SSL/TLS vulnerability scanning with JSON + text parsing"""
    try:
        json_file = f"/tmp/testssl_{abs(hash(subdomain))}.json"
        cmd = f"testssl.sh --jsonfile {json_file} --quiet --color 0 {subdomain}"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=180)

        vulnerabilities = []

        # Parse JSON output
        if os.path.exists(json_file):
            try:
                with open(json_file, "r", encoding="utf-8", errors="ignore") as handle:
                    entries = json.load(handle)
                    if isinstance(entries, list):
                        for entry in entries:
                            sev = (entry.get("severity", "") or "").upper()
                            finding = entry.get("finding", "")
                            eid = entry.get("id", "")
                            cves = re.findall(r'CVE-\d{4}-\d{4,7}', str(entry), re.IGNORECASE)

                            if sev in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
                                vulnerabilities.append({
                                    "name": f"SSL: {eid}",
                                    "severity": sev.lower(),
                                    "tool": "testssl",
                                    "description": finding[:300],
                                    "matched_at": subdomain,
                                    "cves": sorted(set(c.upper() for c in cves))
                                })
                os.remove(json_file)
            except Exception as e:
                logger.warning(f"testssl JSON parse error: {e}")

        # Fallback: parse text output
        if not vulnerabilities and result.stdout:
            for line in result.stdout.split('\n'):
                if any(vuln in line.lower() for vuln in ["vulnerable", "weak", "insecure", "deprecated"]):
                    if "NOT vulnerable" in line or "not affected" in line.lower():
                        continue
                    severity = "high" if "vulnerable" in line.lower() else "medium"
                    cves = re.findall(r'CVE-\d{4}-\d{4,7}', line, re.IGNORECASE)
                    vulnerabilities.append({
                        "name": "SSL/TLS Vulnerability",
                        "severity": severity,
                        "tool": "testssl",
                        "description": line.strip()[:300],
                        "matched_at": subdomain,
                        "cves": sorted(set(c.upper() for c in cves))
                    })

        logger.info(f"testssl for {subdomain}: {len(vulnerabilities)} findings")
        return {
            "tool": "testssl",
            "vulnerabilities": vulnerabilities,
            "raw_output": _truncate_output(result.stdout)
        }
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        logger.warning(f"testssl execution failed: {e}")
        return {"tool": "testssl", "vulnerabilities": []}


def _run_wafw00f(target: str) -> dict:
    """Run wafw00f for WAF detection and technology enrichment"""
    try:
        cmd = f"wafw00f {target} -o - -f json"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)

        waf_name = ""
        technologies = []

        if result.returncode == 0 and result.stdout.strip():
            # Try JSON output
            try:
                data = json.loads(result.stdout.strip())
                if isinstance(data, list) and data:
                    waf_name = data[0].get("firewall", "") or data[0].get("waf", "")
                elif isinstance(data, dict):
                    waf_name = data.get("firewall", "") or data.get("waf", "")
            except (json.JSONDecodeError, TypeError):
                pass

        # Fallback: parse text
        if not waf_name and result.stdout:
            for line in result.stdout.split('\n'):
                if "is behind" in line.lower():
                    parts = line.split("is behind")
                    if len(parts) > 1:
                        waf_name = parts[1].strip().rstrip(".")

        if waf_name and waf_name.lower() not in ("none", "generic", ""):
            technologies.append(f"WAF: {waf_name}")

        logger.info(f"wafw00f for {target}: WAF={waf_name or 'None detected'}")
        return {
            "tool": "wafw00f",
            "waf": waf_name,
            "technologies": technologies,
            "raw_output": _truncate_output(result.stdout)
        }
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        logger.warning(f"wafw00f execution failed: {e}")
        return {"tool": "wafw00f", "waf": "", "technologies": []}


def _run_curl_headers(target: str, subdomain: str) -> dict:
    """Run curl to extract HTTP response headers for technology detection"""
    try:
        cmd = f"curl -s -I -L -m 15 {target}"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=20)

        technologies = []
        headers_dict = {}

        if result.returncode == 0 and result.stdout:
            for line in result.stdout.split('\n'):
                if ':' in line:
                    key, _, value = line.partition(':')
                    key = key.strip().lower()
                    value = value.strip()
                    if not key or not value:
                        continue
                    headers_dict[key] = value

                    if key == "server" and value:
                        technologies.append(value)
                    elif key == "x-powered-by" and value:
                        technologies.append(value)
                    elif key == "set-cookie":
                        if "PHPSESSID" in value:
                            technologies.append("PHP")
                        elif "ASP.NET" in value:
                            technologies.append("ASP.NET")
                        elif "JSESSIONID" in value:
                            technologies.append("Java")
                    elif key == "x-aspnet-version":
                        technologies.append(f"ASP.NET {value}")
                    elif key == "x-generator" and value:
                        technologies.append(value)

            technologies = list(dict.fromkeys(t for t in technologies if t))

        logger.info(f"curl for {target}: {len(technologies)} techs from headers")
        return {
            "tool": "curl",
            "technologies": technologies,
            "headers": headers_dict,
            "raw_output": _truncate_output(result.stdout)
        }
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        logger.warning(f"curl execution failed: {e}")
        return {"tool": "curl", "technologies": [], "headers": {}}


def _run_gobuster(target: str) -> dict:
    """Run gobuster for directory brute-force with structured result parsing"""
    try:
        gobuster_path = _resolve_tool_path("gobuster")
        wordlist = _resolve_wordlist_path()
        if not wordlist:
            return {"tool": "gobuster", "results": [], "vulnerabilities": [], "error": "wordlist not found"}

        cmd = f"{gobuster_path} dir -u {target} -w {wordlist} -t 40 -q --timeout 10s -z --no-error"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)

        results = []
        vulnerabilities = []
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().splitlines():
                line = line.strip()
                # Match formats: /path (Status: 200) OR /path  [Status: 200]
                path_match = re.match(r'^(/[^\s]*)\s+\(?Status:\s*(\d+)\)?', line)
                if not path_match:
                    path_match = re.match(r'^(/[^\s]*)\s+\[Status:\s*(\d+)', line)
                if path_match:
                    path = path_match.group(1)
                    status = int(path_match.group(2))
                    results.append({"path": path, "status": status})
                    if status in [401, 403]:
                        vulnerabilities.append({
                            "name": f"Protected Path ({status})",
                            "severity": "medium",
                            "tool": "gobuster",
                            "description": f"Discovered protected path: {path} (HTTP {status})",
                            "matched_at": f"{target}{path}",
                            "cves": []
                        })
                    elif status in [200, 204]:
                        vulnerabilities.append({
                            "name": "Accessible Directory",
                            "severity": "info",
                            "tool": "gobuster",
                            "description": f"Found accessible directory: {path}",
                            "matched_at": f"{target}{path}",
                            "cves": []
                        })

        logger.info(f"gobuster for {target}: {len(results)} dirs, {len(vulnerabilities)} findings")
        return {
            "tool": "gobuster",
            "results": results,
            "vulnerabilities": vulnerabilities,
            "raw_output": _truncate_output(result.stdout)
        }
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        logger.warning(f"Gobuster execution failed: {e}")
        return {"tool": "gobuster", "results": [], "vulnerabilities": []}


def _compute_risk_score(results: dict) -> dict:
    """Compute a risk score from scan results — no Ollama needed."""
    score = 0
    risks = []
    fixes = []

    vulns = results.get("vulnerabilities", [])
    ports = results.get("open_ports", []) or []
    techs = results.get("httpx_tech", []) or results.get("technologies", []) or []
    http_status = results.get("httpx_status_code", 0)
    tls_version = results.get("httpx_tls_version", "")
    has_tls = bool(results.get("httpx_tls_subject_cn") or results.get("httpx_tls_probe_status"))

    # ── Vulnerability-based scoring ─────────────────────────────────
    critical_vulns = [v for v in vulns if isinstance(v, dict) and v.get("severity") == "critical"]
    high_vulns = [v for v in vulns if isinstance(v, dict) and v.get("severity") == "high"]
    medium_vulns = [v for v in vulns if isinstance(v, dict) and v.get("severity") == "medium"]

    if critical_vulns:
        score += min(len(critical_vulns) * 15, 40)
        risks.append(f"{len(critical_vulns)} critical vulnerabilities detected")
        fixes.append("Immediately patch critical vulnerabilities")
    if high_vulns:
        score += min(len(high_vulns) * 8, 25)
        risks.append(f"{len(high_vulns)} high-severity vulnerabilities")
        fixes.append("Prioritize high-severity vulnerability remediation")
    if medium_vulns:
        score += min(len(medium_vulns) * 3, 10)

    # ── CVE scoring ─────────────────────────────────────────────────
    cves = results.get("cves", [])
    if cves:
        score += min(len(cves) * 10, 30)
        risks.append(f"{len(cves)} known CVEs: {', '.join(cves[:5])}")
        fixes.append("Apply patches for known CVEs immediately")

    # ── Port exposure ───────────────────────────────────────────────
    sensitive_ports = {21, 22, 23, 25, 110, 143, 445, 3306, 3389, 5432, 6379, 8080, 8443, 9200}
    exposed = [p for p in ports if p in sensitive_ports]
    if len(ports) > 10:
        score += 10
        risks.append(f"{len(ports)} open ports detected — large attack surface")
        fixes.append("Close unnecessary ports and apply firewall rules")
    if exposed:
        score += len(exposed) * 5
        risks.append(f"Sensitive ports exposed: {exposed}")
        fixes.append("Restrict access to management/database ports")

    # ── TLS/SSL ─────────────────────────────────────────────────────
    if not has_tls and http_status > 0:
        score += 15
        risks.append("No TLS/SSL encryption — data in transit is exposed")
        fixes.append("Enable HTTPS with a valid TLS certificate")
    elif tls_version and tls_version in ("tls10", "tls11"):
        score += 10
        risks.append(f"Outdated TLS version: {tls_version}")
        fixes.append("Upgrade to TLS 1.2 or TLS 1.3")

    # ── HTTP status ─────────────────────────────────────────────────
    if http_status == 0:
        score = max(score, 5)  # Unreachable — low risk by default

    # ── Directory exposure ──────────────────────────────────────────
    dir_vulns = [v for v in vulns if isinstance(v, dict) and v.get("tool") in ("ffuf", "dirsearch")]
    if len(dir_vulns) > 20:
        score += 8
        risks.append(f"{len(dir_vulns)} accessible directories/paths found")
        fixes.append("Review exposed directories and restrict unauthorized access")

    # Clamp
    score = min(score, 100)

    # Determine level
    if score >= 80:
        level = "CRITICAL"
    elif score >= 60:
        level = "HIGH"
    elif score >= 40:
        level = "MEDIUM"
    elif score >= 20:
        level = "LOW"
    else:
        level = "MINIMAL"

    if not risks:
        risks.append("No significant risks identified from automated scanning")

    summary = (
        f"Risk level: {level} ({score}/100). "
        f"{len(vulns)} vulnerabilities, {len(ports)} open ports, "
        f"{'TLS enabled' if has_tls else 'No TLS'}. "
        f"{len(techs)} technologies detected."
    )

    return {
        "risk_score": score,
        "risk_level": level,
        "summary": summary,
        "identified_risks": risks[:10],
        "recommended_fixes": fixes[:10],
    }


def _merge_scan_results(main_results: dict, tool_results: dict):
    """Merge tool results into main results for frontend cards"""
    tool = tool_results.get("tool", "")

    if "tool_outputs" not in main_results:
        main_results["tool_outputs"] = {}
    
    if tool == "httpx":
        main_results["httpx_status_code"] = tool_results.get("status_code", 0)
        main_results["httpx_content_length"] = tool_results.get("content_length", 0) 
        main_results["httpx_title"] = tool_results.get("title", "")
        main_results["httpx_webserver"] = tool_results.get("webserver", "")
        main_results["httpx_tech"] = tool_results.get("httpx_tech", [])
        main_results["httpx_tls_probe_status"] = tool_results.get("tls", False)
        
        # CRITICAL FIX: If httpx got a response, we KNOW ports 80/443 are open
        status_code = tool_results.get("status_code", 0)
        if status_code > 0:  # Valid HTTP response
            # Infer ports from httpx success
            inferred_ports = []
            if status_code in [200, 301, 302, 400, 401, 403, 404, 500]:
                # HTTP port 80 is likely open
                inferred_ports.append({"port": 80, "protocol": "tcp", "state": "open", "service": "http", "version": ""})
            if tool_results.get("httpx_tls_probe_status") or tool_results.get("tls"):
                # HTTPS port 443 is open
                inferred_ports.append({"port": 443, "protocol": "tcp", "state": "open", "service": "https", "version": ""})
            # Add inferred ports if not already detected
            existing_port_nums = {p.get("port") for p in main_results.get("ports", [])}
            for inferred_port in inferred_ports:
                if inferred_port["port"] not in existing_port_nums:
                    main_results["ports"].append(inferred_port)
                    if inferred_port["port"] not in main_results.get("open_ports", []):
                        main_results["open_ports"].append(inferred_port["port"])
            # Update nmap open_ports
            if main_results.get("open_ports"):
                main_results["open_ports"] = sorted(set(main_results["open_ports"]))
                main_results["nmap"] = {"open_ports": main_results["open_ports"]}
        
        # Use httpx_a field directly if available, otherwise fall back to ip field
        if tool_results.get("httpx_a"):
            main_results["httpx_a"] = tool_results.get("httpx_a")
        elif tool_results.get("ip"):
            main_results["httpx_a"] = [tool_results.get("ip")]
        if tool_results.get("cname"):
            main_results["httpx_cname"] = tool_results.get("cname")
        
        # Add geolocation data - ALWAYS enrich if we have IP (with aggressive fallback)
        if tool_results.get("location"):
            location_data = tool_results.get("location", {})
            if "location" not in main_results:
                main_results["location"] = {}
            main_results["location"].update({
                "ip": location_data.get("ip") or tool_results.get("ip", ""),
                "country": location_data.get("country", ""),
                "city": location_data.get("city", ""),
                "latitude": location_data.get("latitude", 0.0),
                "longitude": location_data.get("longitude", 0.0)
            })
            logger.info(f"📍 httpx location merged: {main_results['location'].get('city', 'N/A')}, {main_results['location'].get('country', 'N/A')} (IP: {main_results['location'].get('ip')})")   
        elif tool_results.get("ip") or tool_results.get("httpx_a"):
            # If location not in results but we have IP, fetch it now (CRITICAL PATH)
            ip_to_lookup = tool_results.get("ip") or (tool_results.get("httpx_a", [])[0] if tool_results.get("httpx_a") else None)
            if ip_to_lookup:
                logger.info(f"🔍 httpx: Fetching missing geolocation for IP {ip_to_lookup}")
                fetched_location = _get_ip_geolocation(ip_to_lookup)
                main_results["location"] = fetched_location
                logger.info(f"✅ Geolocation fetched: {fetched_location}")
            else:
                logger.warning("⚠️ No IP available for geolocation lookup")

        # STEP 1: Copy ALL direct httpx_tls_* fields from runner (these are pre-extracted, most reliable)
        tls_direct_fields = [
            "httpx_tls_host", "httpx_tls_port", "httpx_tls_version", "httpx_tls_cipher",
            "httpx_tls_subject_cn", "httpx_tls_issuer_cn", "httpx_tls_not_before", "httpx_tls_not_after",
            "httpx_tls_fingerprint_hash", "httpx_tls_wildcard_certificate",
            "httpx_tls_subject_an", "httpx_tls_issuer_org"
        ]
        for field in tls_direct_fields:
            val = tool_results.get(field)
            if val is not None and val != "" and val != []:
                main_results[field] = val
        
        # STEP 2: Fill gaps from tls_details raw dict (only if direct keys didn't provide the value)
        tls_details = tool_results.get("tls_details", {}) if isinstance(tool_results.get("tls_details"), dict) else {}
        if tls_details:
            if not main_results.get("httpx_tls_version"):
                main_results["httpx_tls_version"] = tls_details.get("tls_version") or tls_details.get("version") or tls_details.get("protocol") or ""
            if not main_results.get("httpx_tls_subject_cn"):
                main_results["httpx_tls_subject_cn"] = tls_details.get("subject_cn") or tls_details.get("subject") or ""
            if not main_results.get("httpx_tls_issuer_cn"):
                main_results["httpx_tls_issuer_cn"] = tls_details.get("issuer_cn") or tls_details.get("issuer") or ""
            if not main_results.get("httpx_tls_not_before"):
                main_results["httpx_tls_not_before"] = tls_details.get("not_before") or tls_details.get("notbefore") or ""
            if not main_results.get("httpx_tls_not_after"):
                main_results["httpx_tls_not_after"] = tls_details.get("not_after") or tls_details.get("notafter") or ""
            if not main_results.get("httpx_tls_dns_names"):
                main_results["httpx_tls_dns_names"] = tls_details.get("dns_names") or tls_details.get("subject_an") or []
        
        # STEP 3: Build ssl_certificate dict for frontend (SubdomainCardSubfinder checks this first)
        if main_results.get("httpx_tls_subject_cn") or main_results.get("httpx_tls_issuer_cn") or main_results.get("httpx_tls_not_after"):
            main_results["ssl_certificate"] = {
                "subject_cn": main_results.get("httpx_tls_subject_cn", ""),
                "issuer_cn": main_results.get("httpx_tls_issuer_cn", ""),
                "not_after": main_results.get("httpx_tls_not_after", ""),
                "not_before": main_results.get("httpx_tls_not_before", ""),
            }
        
        # Add to general tech list
        if tool_results.get("technologies"):
            main_results["technologies"].extend(tool_results["technologies"])
    
    elif tool == "dnsx":
        # Merge DNSX results
        if tool_results.get("dnsx_a"):
            main_results["dnsx_a"] = tool_results.get("dnsx_a")
            # CRITICAL FIX: Copy dnsx IPs to httpx_a if httpx didn't provide any
            if not main_results.get("httpx_a"):
                main_results["httpx_a"] = tool_results.get("dnsx_a")
                # Fetch geolocation for first IP
                if tool_results.get("dnsx_a") and len(tool_results["dnsx_a"]) > 0:
                    ip_addr = tool_results["dnsx_a"][0]
                    main_results["location"] = _get_ip_geolocation(ip_addr)
        if tool_results.get("dnsx_host"):
            main_results["dnsx_host"] = tool_results.get("dnsx_host")
        if tool_results.get("dnsx_status_code"):
            main_results["dnsx_status_code"] = tool_results.get("dnsx_status_code")
        if tool_results.get("dnsx_ttl"):
            main_results["dnsx_ttl"] = tool_results.get("dnsx_ttl")
        if tool_results.get("dnsx_resolver"):
            main_results["dnsx_resolver"] = tool_results.get("dnsx_resolver")
        if tool_results.get("dnsx_all"):
            main_results["dnsx_all"] = tool_results.get("dnsx_all")
        if tool_results.get("dnsx_timestamp"):
            main_results["dnsx_timestamp"] = tool_results.get("dnsx_timestamp")
        if tool_results.get("dnsx_raw_resp"):
            main_results["dnsx_raw_resp"] = tool_results.get("dnsx_raw_resp")
            
    elif tool == "nuclei":
        vulnerabilities = tool_results.get("vulnerabilities", [])
        main_results["vulnerabilities"].extend(vulnerabilities)
        
        # Extract and aggregate CVEs
        if not main_results.get("cves"):
            main_results["cves"] = []
        for vuln in vulnerabilities:
            if isinstance(vuln, dict) and "cves" in vuln:
                cve_list = vuln["cves"]
                if isinstance(cve_list, list):
                    main_results["cves"].extend(cve_list)
        main_results["cves"] = sorted(set(main_results.get("cves", [])))
        main_results["total_cves"] = len(main_results.get("cves", []))
        
    elif tool in ("nmap", "masscan", "naabu"):
        ports = tool_results.get("ports", [])
        main_results["ports"].extend(ports)
        open_ports = sorted({p.get("port") for p in ports if isinstance(p, dict) and p.get("port")})
        if open_ports:
            main_results["open_ports"] = sorted(set(main_results.get("open_ports", []) + open_ports))
            main_results["nmap"] = {"open_ports": main_results["open_ports"]}
        if ports:
            has_port_finding = any(v.get("name") == "Open ports detected" for v in main_results["vulnerabilities"])
            if not has_port_finding:
                main_results["vulnerabilities"].append({
                    "name": "Open ports detected",
                    "severity": "info",
                    "tool": tool,
                    "description": f"Discovered {len(ports)} open ports."
                })
        if tool_results.get("ttl"):
            main_results["ttl"] = tool_results.get("ttl")
        # Merge technologies from nmap service version detection
        tool_techs = tool_results.get("technologies", [])
        if tool_techs:
            main_results["technologies"].extend(tool_techs)
            main_results["httpx_tech"].extend(tool_techs)
        if tool_results.get("os_guess"):
            main_results["os_guess"] = tool_results["os_guess"]
        
    elif tool == "whatweb":
        technologies = tool_results.get("technologies", [])
        plugins = tool_results.get("plugins", {})
        if technologies:
            main_results["technologies"].extend(technologies)
            main_results["httpx_tech"].extend(technologies)
            logger.info(f"whatweb merged {len(technologies)} technologies: {technologies[:5]}")
        # Store whatweb plugins for frontend detail panel
        if plugins:
            main_results["whatweb"] = {"plugins": plugins}

    elif tool == "tlsx":
        tls_data = tool_results.get("tls", {}) if isinstance(tool_results.get("tls"), dict) else {}
        if tls_data:
            # Use pre-extracted httpx_tls_* fields from enriched tlsx runner
            tls_fields = [
                "httpx_tls_host", "httpx_tls_port", "httpx_tls_version",
                "httpx_tls_cipher", "httpx_tls_subject_cn", "httpx_tls_subject_an",
                "httpx_tls_issuer_cn", "httpx_tls_issuer_org", "httpx_tls_not_before",
                "httpx_tls_not_after", "httpx_tls_fingerprint_hash",
                "httpx_tls_wildcard_certificate", "httpx_tls_probe_status"
            ]
            for field in tls_fields:
                val = tool_results.get(field)
                if val is not None and val != "" and val != [] and val != {}:
                    existing = main_results.get(field)
                    # Only fill gaps — httpx is primary, tlsx supplements
                    if not existing or existing in (False, 0, "", [], {}):
                        main_results[field] = val
            # Also merge raw tls_data fields as fallback
            if not main_results.get("httpx_tls_version"):
                main_results["httpx_tls_version"] = tls_data.get("tls_version") or tls_data.get("version", "")
            if not main_results.get("httpx_tls_subject_cn"):
                main_results["httpx_tls_subject_cn"] = tls_data.get("subject_cn") or tls_data.get("subject", "")
            if not main_results.get("httpx_tls_issuer_cn"):
                main_results["httpx_tls_issuer_cn"] = tls_data.get("issuer_cn") or tls_data.get("issuer", "")
            if not main_results.get("httpx_tls_not_before"):
                main_results["httpx_tls_not_before"] = tls_data.get("not_before") or tls_data.get("notbefore", "")
            if not main_results.get("httpx_tls_not_after"):
                main_results["httpx_tls_not_after"] = tls_data.get("not_after") or tls_data.get("notafter", "")
            main_results["httpx_tls_dns_names"] = tls_data.get("dns_names") or main_results.get("httpx_tls_dns_names")
            main_results["httpx_tls_probe_status"] = True  # tlsx succeeded
            # Build ssl_certificate dict if we now have TLS data (fills gap if httpx didn't set it)
            if not main_results.get("ssl_certificate") and (main_results.get("httpx_tls_subject_cn") or main_results.get("httpx_tls_issuer_cn") or main_results.get("httpx_tls_not_after")):
                main_results["ssl_certificate"] = {
                    "subject_cn": main_results.get("httpx_tls_subject_cn", ""),
                    "issuer_cn": main_results.get("httpx_tls_issuer_cn", ""),
                    "not_after": main_results.get("httpx_tls_not_after", ""),
                    "not_before": main_results.get("httpx_tls_not_before", ""),
                }
            logger.info(f"tlsx merged TLS: CN={main_results.get('httpx_tls_subject_cn')}, cipher={main_results.get('httpx_tls_cipher')}, version={main_results.get('httpx_tls_version')}")

    elif tool == "ffuf":
        ffuf_results = tool_results.get("results", [])
        main_results["ffuf"] = {"results": ffuf_results}
        main_results["ffuf_results"] = ffuf_results  # Flat field for frontend compatibility
        # Convert FFUF findings to vulnerabilities
        for item in ffuf_results[:50]:  # Limit to top 50 to avoid flooding
            status = item.get("status", 0)
            url = item.get("url", "")
            # Interesting findings: redirects, auth required, forbidden
            if status in [301, 302, 307, 401, 403]:
                severity = "medium" if status in [401, 403] else "low"
                main_results["vulnerabilities"].append({
                    "name": f"Directory/Path Found ({status})",
                    "severity": severity,
                    "tool": "ffuf",
                    "description": f"Discovered directory: {url} (HTTP {status})",
                    "matched_at": url,
                    "cves": []
                })
            elif status in [200, 204]:
                main_results["vulnerabilities"].append({
                    "name": "Accessible Path Found",
                    "severity": "info",
                    "tool": "ffuf",
                    "description": f"Found accessible path: {url}",
                    "matched_at": url,
                    "cves": []
                })

    elif tool == "dirsearch":
        dirsearch_results = tool_results.get("results", [])
        main_results["dirsearch"] = {"results": dirsearch_results}
        # Convert dirsearch findings to vulnerabilities
        for item in dirsearch_results[:50]:  # Limit to top 50
            status = item.get("status", 0)
            url = item.get("url", "")
            if status in [301, 302, 307, 401, 403]:
                severity = "medium" if status in [401, 403] else "low"
                main_results["vulnerabilities"].append({
                    "name": f"Directory Found ({status})",
                    "severity": severity,
                    "tool": "dirsearch",
                    "description": f"Discovered directory: {url} (HTTP {status})",
                    "matched_at": url,
                    "cves": []
                })
            elif status in [200, 204]:
                main_results["vulnerabilities"].append({
                    "name": "Accessible Directory",
                    "severity": "info",
                    "tool": "dirsearch",
                    "description": f"Found accessible directory: {url}",
                    "matched_at": url,
                    "cves": []
                })
        
    elif tool == "subfinder":
        # Subfinder results handled separately for discovery
        pass

    elif tool == "nikto":
        vulnerabilities = tool_results.get("vulnerabilities", [])
        main_results["vulnerabilities"].extend(vulnerabilities)
        tool_techs = tool_results.get("technologies", [])
        if tool_techs:
            main_results["technologies"].extend(tool_techs)
            main_results["httpx_tech"].extend(tool_techs)
        # Extract CVEs from nikto findings
        for vuln in vulnerabilities:
            if isinstance(vuln, dict):
                for cve in vuln.get("cves", []):
                    if cve not in main_results.get("cves", []):
                        main_results.setdefault("cves", []).append(cve)

    elif tool == "testssl":
        vulnerabilities = tool_results.get("vulnerabilities", [])
        main_results["vulnerabilities"].extend(vulnerabilities)
        for vuln in vulnerabilities:
            if isinstance(vuln, dict):
                for cve in vuln.get("cves", []):
                    if cve not in main_results.get("cves", []):
                        main_results.setdefault("cves", []).append(cve)

    elif tool == "wafw00f":
        tool_techs = tool_results.get("technologies", [])
        waf_name = tool_results.get("waf", "")
        if tool_techs:
            main_results["technologies"].extend(tool_techs)
            main_results["httpx_tech"].extend(tool_techs)
        if waf_name:
            main_results["waf"] = waf_name

    elif tool == "curl":
        tool_techs = tool_results.get("technologies", [])
        if tool_techs:
            main_results["technologies"].extend(tool_techs)
            main_results["httpx_tech"].extend(tool_techs)
        headers = tool_results.get("headers", {})
        if headers:
            main_results["response_headers"] = headers

    elif tool == "gobuster":
        vulnerabilities = tool_results.get("vulnerabilities", [])
        main_results["vulnerabilities"].extend(vulnerabilities)
        gobuster_results = tool_results.get("results", [])
        if gobuster_results:
            main_results["gobuster"] = {"results": gobuster_results}

    # Merge generic findings — keep them separate as info-level items
    findings = tool_results.get("findings", [])
    if findings:
        for f in findings:
            if isinstance(f, dict):
                sev = (f.get("severity") or "info").lower()
                if sev in ("critical", "high", "medium", "low"):
                    main_results["vulnerabilities"].append(f)
                # info-level findings will be filtered in post-processing
                else:
                    main_results["vulnerabilities"].append(f)
            else:
                main_results["vulnerabilities"].append(f)

    raw_output = tool_results.get("raw_output") or tool_results.get("output")
    if raw_output:
        main_results["tool_outputs"][tool] = {
            "raw_output": raw_output
        }


def main():
    parser = argparse.ArgumentParser(description='HexStrike AI Server')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=8888, help='Port to bind to')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    
    logger.info(f"🚀 Starting HexStrike AI Server on {args.host}:{args.port}")
    logger.info(f"📊 Loaded {len(AVAILABLE_TOOLS)} security tools")
    
    app.run(
        host=args.host,
        port=args.port,
        debug=args.debug
    )


if __name__ == '__main__':
    main()
