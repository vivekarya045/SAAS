#!/usr/bin/env python3
"""
HexStrike AI Server - Intelligent Security Scanner
Scanning Engine microservice: executes 20+ security tools against targets.
"""

import argparse
import os
import logging
import re
import json
import shlex
import socket
import ssl
import threading
import subprocess
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from flask import Flask, request, jsonify

# ── Logging ────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# ──────────────────────────────────────────────────────────────────────
# Available security tools
# ──────────────────────────────────────────────────────────────────────
AVAILABLE_TOOLS = {
    "subfinder": {"category": "discovery", "speed": "fast", "priority": 1},
    "httpx":     {"category": "verification", "speed": "fast", "priority": 1},
    "nuclei":    {"category": "vulnerability", "speed": "fast", "priority": 1},
    "whatweb":   {"category": "fingerprint", "speed": "fast", "priority": 2},
    "nmap":      {"category": "scanning", "speed": "medium", "priority": 2},
    "naabu":     {"category": "scanning", "speed": "fast", "priority": 2},
    "dnsx":      {"category": "dns", "speed": "fast", "priority": 1},
    "ffuf":      {"category": "fuzzing", "speed": "medium", "priority": 2},
    "nikto":     {"category": "vulnerability", "speed": "medium", "priority": 3},
    # "amass":     {"category": "discovery", "speed": "slow", "priority": 3},  # REMOVED — redundant with subfinder for subdomain discovery
    "gobuster":  {"category": "fuzzing", "speed": "medium", "priority": 2},
    "wpscan":    {"category": "cms", "speed": "medium", "priority": 3},
    "testssl":   {"category": "ssl", "speed": "medium", "priority": 3},
    "tlsx":      {"category": "ssl", "speed": "fast", "priority": 2},
    "sqlmap":    {"category": "exploitation", "speed": "slow", "priority": 3},
    "masscan":   {"category": "scanning", "speed": "fast", "priority": 2},
    "dirsearch": {"category": "fuzzing", "speed": "medium", "priority": 2},
    "waybackurls": {"category": "recon", "speed": "fast", "priority": 2},
    "gau":       {"category": "recon", "speed": "fast", "priority": 2},
}


# ──────────────────────────────────────────────────────────────────────
# Input sanitization
# ──────────────────────────────────────────────────────────────────────
def _sanitize_hostname(value: str) -> str:
    """Validate and return a safe hostname/domain. Raises ValueError if invalid."""
    value = value.strip()
    if not value:
        raise ValueError("Empty hostname")
    # Strip protocol prefixes for validation
    raw = value.replace('http://', '').replace('https://', '').split('/')[0].split(':')[0]
    if not all(c.isalnum() or c in '.-' for c in raw):
        raise ValueError(f"Invalid hostname characters: {raw}")
    if len(raw) > 253:
        raise ValueError("Hostname too long")
    return value


# ──────────────────────────────────────────────────────────────────────
# Geolocation helper
# ──────────────────────────────────────────────────────────────────────
def _get_ip_geolocation(ip: str) -> dict:
    """Get geolocation data for an IP using multi-API fallback chain."""
    fallback = {"ip": ip or "", "country": "", "city": "", "latitude": 0.0, "longitude": 0.0}
    if not ip:
        return fallback

    # Validate IP format to prevent SSRF
    if not re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', ip):
        return fallback

    try:
        r = requests.get(
            f"https://ipwho.is/{ip}", timeout=5)
        if r.status_code == 200:
            d = r.json()
            if d.get("success"):
                result = {"ip": ip, "country": d.get("country", ""), "city": d.get("city", ""),
                          "latitude": d.get("latitude", 0.0), "longitude": d.get("longitude", 0.0)}
                logger.info(f"📍 Geo({ip}): {result['city']}, {result['country']} [ipwho.is]")
                return result
    except Exception:
        pass

    try:
        r = requests.get(
            f"http://ip-api.com/json/{ip}?fields=status,country,city,lat,lon", timeout=5)
        if r.status_code == 200:
            d = r.json()
            if d.get("status") == "success":
                result = {"ip": ip, "country": d.get("country", ""), "city": d.get("city", ""),
                          "latitude": d.get("lat", 0.0), "longitude": d.get("lon", 0.0)}
                logger.info(f"📍 Geo({ip}): {result['city']}, {result['country']} [ip-api]")
                return result
    except Exception:
        pass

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


# ──────────────────────────────────────────────────────────────────────
# Tool path / wordlist / resolvers helpers
# ──────────────────────────────────────────────────────────────────────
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
    resolvers_path = "/tmp/hexstrike_resolvers.txt"
    if not os.path.exists(resolvers_path):
        resolvers = ["1.1.1.1", "1.0.0.1", "8.8.8.8", "8.8.4.4", "9.9.9.9"]
        with open(resolvers_path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(resolvers))
    return resolvers_path


def _truncate_output(output: str, limit: int = 8000) -> str:
    if not output:
        return ""
    return output if len(output) <= limit else output[:limit] + "\n...[truncated]"


_ANSI_ESCAPE_RE = re.compile(r'\x1B\[[0-?]*[ -/]*[@-~]')


def _sanitize_technology_entries(entries: list) -> list:
    """Keep only clean technology labels; drop ANSI noise, URLs, IPs, and header tokens."""
    cleaned = []
    seen = set()

    for entry in entries or []:
        if not isinstance(entry, str):
            continue

        value = _ANSI_ESCAPE_RE.sub("", entry)
        value = re.sub(r'[\x00-\x1f\x7f]', '', value)
        value = re.sub(r'^\s*m\s+', '', value, flags=re.IGNORECASE)
        value = re.sub(r'\s+', ' ', value).strip(" \t\r\n\"'`|,;")
        if not value or len(value) < 2:
            continue

        lower = value.lower()

        # Drop non-technology noise often leaked by scanner stdout parsing.
        if lower.startswith(("http://", "https://", "/")):
            continue
        if re.fullmatch(r'\d{1,3}(?:\.\d{1,3}){3}', value):
            continue
        if "just a moment" in lower:
            continue
        # Drop raw DNS output lines (A/AAAA/CNAME/etc.) and dig pseudo section noise.
        if lower.startswith(";;") or "opt pseudosection" in lower or lower.startswith("edns:"):
            continue
        if re.search(r'\b(?:in)\s+(?:a|aaaa|cname|mx|ns|txt|soa|srv|caa)\b', lower):
            continue
        # Drop country/header-policy and browser-directive noise.
        if re.fullmatch(r'[A-Z]{2,}(?:\s+[A-Z]{2,})+', value) and len(value) > 5:
            continue
        if lower in {
            "sameorigin", "ie=edge", "cf-mitigated", "critical-ch",
            "origin-agent-cluster", "permissions-policy", "referrer-policy",
            "cross-origin-embedder-policy", "cross-origin-opener-policy",
            "cross-origin-resource-policy", "x-content-type-options", "server-timing"
        }:
            continue
        if "max-age=" in lower and ("includesubdomains" in lower or "preload" in lower):
            continue
        if value.count(",") >= 3 and "-" in value:
            continue
        if ";" in value and "=" in value:
            continue
        if "@" in value and "." in value:
            continue
        if lower in {"redirecting...", "redirecting", "none", "unknown", "text/javascript"}:
            continue
        if lower.startswith("x-") and " " not in value and ":" not in value:
            continue

        key = lower
        if key in seen:
            continue
        seen.add(key)
        cleaned.append(value)

    return cleaned


# ──────────────────────────────────────────────────────────────────────
# Protocol detection cache
# ──────────────────────────────────────────────────────────────────────
_protocol_cache = {}
_protocol_cache_lock = threading.Lock()


def _detect_target_url(subdomain: str) -> str:
    if subdomain.startswith("http://") or subdomain.startswith("https://"):
        return subdomain

    with _protocol_cache_lock:
        cached = _protocol_cache.get(subdomain)
    if cached:
        return cached

    https_url = f"https://{subdomain}"
    http_url = f"http://{subdomain}"
    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        with socket.create_connection((subdomain, 443), timeout=4) as sock:
            with ctx.wrap_socket(sock, server_hostname=subdomain) as ssock:
                ssock.close()
        chosen = https_url
    except Exception:
        try:
            with socket.create_connection((subdomain, 80), timeout=4) as sock:
                sock.close()
            chosen = http_url
        except Exception:
            chosen = https_url

    with _protocol_cache_lock:
        _protocol_cache[subdomain] = chosen
    return chosen


# ──────────────────────────────────────────────────────────────────────
# DNS resolution
# ──────────────────────────────────────────────────────────────────────
def _resolve_ips(subdomain: str) -> list:
    ips = []
    try:
        infos = socket.getaddrinfo(subdomain, None, socket.AF_INET)
        ips = sorted({info[4][0] for info in infos if info and info[4]})
    except Exception:
        pass

    if ips:
        return ips

    try:
        dnsx_path = _resolve_tool_path("dnsx")
        resolvers_file = _ensure_resolvers_file()
        result = subprocess.run(
            [dnsx_path, "-silent", "-a", "-resp", "-r", resolvers_file, "-retry", "2", "-t", "100"],
            input=subdomain, capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().splitlines():
                matches = re.findall(r"\[(\d+\.\d+\.\d+\.\d+)\]", line)
                for match in matches:
                    ips.append(match)
    except Exception:
        return []

    return sorted(set(ips))


# ══════════════════════════════════════════════════════════════════════
# FLASK ROUTES
# ══════════════════════════════════════════════════════════════════════

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({
        "status": "healthy",
        "server": "hexstrike-scanning-engine",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "tools_available": len(AVAILABLE_TOOLS)
    })


@app.route('/api/tools', methods=['GET'])
def get_available_tools():
    return jsonify({"tools": AVAILABLE_TOOLS, "total_count": len(AVAILABLE_TOOLS)})


# ──────────────────────────────────────────────────────────────────────
# AI Analysis endpoint
# ──────────────────────────────────────────────────────────────────────
@app.route('/api/analyze', methods=['POST'])
def analyze_target():
    data = request.get_json()
    target = (data.get('target') or '').strip()
    raw = target.replace('http://', '').replace('https://', '').split('/')[0].split(':')[0]
    if not raw or not all(c.isalnum() or c in '.-' for c in raw):
        return jsonify({"error": "Invalid target format"}), 400
    logger.info(f"🧠 HexStrike AI analyzing target: {target}")
    analysis = _perform_ai_analysis(target)
    return jsonify(analysis)


def _perform_ai_analysis(target: str) -> dict:
    analysis = {
        "target": target,
        "timestamp": datetime.utcnow().isoformat(),
        "confidence": 0.85,
        "analysis_engine": "hexstrike-ai-v2"
    }
    target_type = _classify_target(target)
    analysis["target_type"] = target_type
    recon_data = _quick_recon(target)
    analysis["recon_data"] = recon_data
    risk_data = _assess_risk(target, recon_data, target_type)
    analysis["risk_assessment"] = risk_data
    analysis["risk_level"] = risk_data["level"]
    detected_techs = _detect_technologies_quick(target, recon_data)
    analysis["detected_technologies"] = detected_techs
    recommended_tools = _select_optimal_tools_ai(target, target_type, risk_data, detected_techs, recon_data)
    analysis["recommended_tools"] = recommended_tools
    attack_vectors = _analyze_attack_vectors(target, detected_techs, recon_data, target_type)
    analysis["attack_vectors"] = attack_vectors
    scan_strategy = _determine_scan_strategy(target_type, risk_data, recon_data)
    analysis["scan_strategy"] = scan_strategy
    analysis["estimated_duration"] = _estimate_duration(recommended_tools, target_type)
    analysis["coverage_score"] = _calculate_coverage_score(recommended_tools, scan_strategy)
    return analysis


def _classify_target(target: str) -> str:
    if re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', target):
        return "ip_address"
    if target.count('.') > 1:
        return "subdomain"
    if ':' in target:
        return "service_with_port"
    return "domain"


def _quick_recon(target: str) -> dict:
    recon = {
        "dns_resolved": False, "http_accessible": False, "https_accessible": False,
        "open_ports": [], "common_services": [], "cdn_detected": False,
        "waf_detected": False, "cloud_provider": None
    }
    domain = target.split(':')[0].replace('http://', '').replace('https://', '')

    try:
        dns_result = subprocess.run(
            ["nslookup", domain], capture_output=True, text=True, timeout=10)
        if dns_result.returncode == 0 and "Name:" in dns_result.stdout:
            recon["dns_resolved"] = True
    except Exception:
        pass

    try:
        requests.head(f"http://{domain}", timeout=5, allow_redirects=True)
        recon["http_accessible"] = True
        recon["common_services"].append("http")
    except Exception:
        pass

    try:
        requests.head(f"https://{domain}", timeout=5, allow_redirects=True)
        recon["https_accessible"] = True
        recon["common_services"].append("https")
    except Exception:
        pass

    for port in [21, 22, 23, 25, 53, 80, 110, 143, 443, 445, 3306, 5432, 8080, 8443]:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((domain, port))
            if result == 0:
                recon["open_ports"].append(port)
                service_name = {
                    21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns",
                    80: "http", 110: "pop3", 143: "imap", 443: "https", 445: "smb",
                    3306: "mysql", 5432: "postgres", 8080: "http-alt", 8443: "https-alt"
                }.get(port, f"port{port}")
                if service_name not in recon["common_services"]:
                    recon["common_services"].append(service_name)
            sock.close()
        except Exception:
            pass

    if recon["http_accessible"]:
        try:
            resp = requests.get(f"http://{domain}", timeout=5)
            if any(waf in resp.headers.get('Server', '').lower()
                   for waf in ['cloudflare', 'akamai', 'cloudfront', 'mod_security']):
                recon["waf_detected"] = True
            if 'cloudflare' in resp.headers.get('Server', '').lower():
                recon["cdn_detected"] = True
                recon["cloud_provider"] = "cloudflare"
        except Exception:
            pass

    return recon


def _assess_risk(target: str, recon_data: dict, target_type: str) -> dict:
    risk = {"level": "medium", "factors": [], "score": 50, "vulnerabilities_expected": []}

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

    if "ftp" in recon_data["common_services"]:
        risk["vulnerabilities_expected"].append("FTP - credential stuffing, weak auth")
    if "ssh" in recon_data["common_services"]:
        risk["vulnerabilities_expected"].append("SSH - brute force, key exchange issues")
    if "mysql" in recon_data["common_services"]:
        risk["vulnerabilities_expected"].append("MySQL - SQL injection, weak creds")
    if "postgres" in recon_data["common_services"]:
        risk["vulnerabilities_expected"].append("PostgreSQL - SQL injection")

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

    return risk


def _detect_technologies_quick(target: str, recon_data: dict) -> list:
    techs = []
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
        except Exception:
            pass

    return list(set(techs))


def _select_optimal_tools_ai(target, target_type, risk_data, detected_techs, recon_data):
    selected_tools = []
    tools_for_type = {
        "domain": ["subfinder", "httpx", "dnsx", "waybackurls"],
        "ip_address": ["nmap", "naabu", "masscan"],
        "service_with_port": ["nmap", "httpx", "tlsx"],
        "subdomain": ["httpx", "nuclei", "testssl"]
    }
    if target_type in tools_for_type:
        selected_tools.extend(tools_for_type[target_type])

    if risk_data["level"] in ["critical", "high"]:
        selected_tools.extend(["nuclei", "testssl", "nikto", "ffuf"])
    elif risk_data["level"] == "medium":
        selected_tools.extend(["nuclei", "whatweb", "dirsearch"])
    else:
        selected_tools.extend(["whatweb", "httpx"])

    for tech in detected_techs:
        if "mysql" in tech:
            selected_tools.extend(["sqlmap", "nmap"])
        if "ssh" in tech:
            selected_tools.extend(["nmap", "naabu"])
        if "web_server" in tech:
            selected_tools.extend(["ffuf", "gobuster", "testssl", "nuclei"])
        if "ftp" in tech:
            selected_tools.extend(["nmap", "naabu"])

    if recon_data["open_ports"]:
        if 443 in recon_data["open_ports"]:
            selected_tools.append("tlsx")
        if 22 in recon_data["open_ports"]:
            selected_tools.append("nmap")
        if 3306 in recon_data["open_ports"] or 5432 in recon_data["open_ports"]:
            selected_tools.append("sqlmap")

    return list(dict.fromkeys(selected_tools))[:12]


def _analyze_attack_vectors(target, detected_techs, recon_data, target_type):
    vectors = []
    if "web_server" in detected_techs:
        vectors.extend(["Web Fuzzing", "SQL Injection", "Template Injection", "XXE"])
    if "mysql_database" in detected_techs:
        vectors.append("SQL Injection")
    if "ssh_service" in detected_techs:
        vectors.extend(["SSH Brute Force", "Key Exchange Weaknesses"])
    if "ftp_service" in detected_techs:
        vectors.extend(["FTP Brute Force", "Anonymous Access"])
    if 3306 in recon_data["open_ports"]:
        vectors.append("Direct Database Attack")
    if 445 in recon_data["open_ports"]:
        vectors.extend(["SMB Exploitation", "Ransomware"])
    return list(set(vectors))


def _determine_scan_strategy(target_type, risk_data, recon_data):
    if risk_data["level"] in ["critical", "high"]:
        return "comprehensive_aggressive"
    elif target_type == "ip_address":
        return "port_focused"
    return "balanced"


def _estimate_duration(tools, target_type):
    base_time = 5
    tool_time = len(tools) * 2
    if target_type == "ip_address":
        tool_time *= 2
    total = base_time + tool_time
    if total < 10:
        return "5-10 minutes"
    elif total < 30:
        return "10-30 minutes"
    elif total < 60:
        return "30-60 minutes"
    return "1-3 hours"


def _calculate_coverage_score(tools, strategy):
    base_score = 40
    tool_categories = {
        "discovery": ["subfinder", "dnsx"],  # amass removed — redundant with subfinder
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


# ──────────────────────────────────────────────────────────────────────
# AI Optimal Tools endpoint
# ──────────────────────────────────────────────────────────────────────
@app.route('/api/tools/optimal', methods=['POST'])
def get_optimal_tools():
    data = request.get_json()
    target = data.get('target', '')
    scan_type = data.get('scan_type', 'comprehensive')
    level = data.get('level', 1)

    ai_analysis = _perform_ai_analysis(target)
    recommended_tools = ai_analysis.get("recommended_tools", [])

    tool_params = {}
    for tool in recommended_tools[:10]:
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
        "target": target, "scan_type": scan_type, "level": level,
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


# ──────────────────────────────────────────────────────────────────────
# Command generation
# ──────────────────────────────────────────────────────────────────────
@app.route('/api/intelligence/generate-command', methods=['POST'])
def generate_command():
    data = request.get_json()
    tool = data.get('tool', '')
    target = data.get('target', '')
    domain = data.get('domain', '')
    mode = data.get('mode', 'subfinder')
    context = data.get('context', {})
    subdomain = domain or target.replace('http://', '').replace('https://', '')
    command = _generate_tool_command(tool, target, subdomain, context)
    return jsonify({"tool": tool, "command": command, "mode": mode, "optimized": True})


def _generate_tool_command(tool, target, subdomain, context):
    wordlist = _resolve_wordlist_path()
    if not wordlist:
        wordlist = "/usr/share/wordlists/dirb/common.txt"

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
        'nikto': f'nikto -h {target} -Tuning 123 -timeout 25 -maxtime 60',
        'ffuf': f'ffuf -u {target}/FUZZ -w {wordlist} -mc 200,204,301,302,307,401,403,405 -t 50 -timeout 5 -maxtime 120 -ac -of json -o /tmp/ffuf_{abs(hash(target))}.json',
        'dirsearch': f'dirsearch -u {target} -w {wordlist} -t 30 -q --timeout=10 --format=json --output=/tmp/dirsearch_{abs(hash(target))}.json',
        'wpscan': f'wpscan --url {target} --enumerate vp,u -t 20 --request-timeout 25 --no-banner',
        'testssl': f'testssl.sh --moderate --quiet {subdomain}',
        'sqlmap': f'sqlmap -u {target} --batch --level=2 --risk=1 --timeout=25 --time-sec=5',
        'gobuster': f'gobuster dir -u {target} -w {wordlist} -t 40 -q --timeout 10s -z',
        'subfinder': f'subfinder -d {subdomain} -silent -all -recursive',
        # 'amass': f'amass enum -passive -d {subdomain} -timeout 10',  # REMOVED — redundant with subfinder
        'gau': f'echo {subdomain} | gau --threads 10 --subs',
        'waybackurls': f'echo {subdomain} | waybackurls',
    }
    return commands.get(tool, f'{tool} {target}')


# ══════════════════════════════════════════════════════════════════════
# SCANNING ENDPOINTS
# ══════════════════════════════════════════════════════════════════════

@app.route('/api/scan/subdomain', methods=['POST'])
def scan_subdomain():
    """Execute scan on a subdomain with real tools — unified + AI-enhanced."""
    try:
        data = request.get_json()
        subdomain = (data.get('subdomain') or '').strip()
        tools = data.get('tools', [])

        # Sanitize input
        if not subdomain or not all(c.isalnum() or c in '.-' for c in subdomain):
            return jsonify({"error": "Invalid subdomain format"}), 400

        # DNS pre-check
        resolved_ips = _resolve_ips(subdomain)
        dns_resolved = len(resolved_ips) > 0

        if not dns_resolved:
            geo = {}
            nxdomain_results = {
                "subdomain": subdomain,
                "vulnerabilities": [], "ports": [], "open_ports": [], "technologies": [],
                "scan_completed": True,
                "httpx_status_code": 0, "httpx_content_length": 0,
                "httpx_title": "NXDOMAIN - Host Not Found",
                "httpx_webserver": "", "httpx_tech": [],
                "httpx_tls_probe_status": False, "httpx_a": [], "dnsx_a": [],
                "dnsx_host": subdomain, "location": geo, "nxdomain": True,
                "tool_outputs": {},
            }
            nxdomain_results["risk_analysis"] = {
                "risk_score": 0, "risk_level": "NONE",
                "summary": f"{subdomain} does not resolve (NXDOMAIN). No attack surface.",
                "identified_risks": ["Host does not resolve — no active services found"],
                "recommended_fixes": ["Remove stale DNS record if subdomain is no longer needed"],
            }
            return jsonify(nxdomain_results)

        # Auto-select full tool arsenal if none specified
        # ── Tool Sets ──
        CORE_BASELINE = [
            'httpx', 'dnsx', 'naabu', 'nmap', 'tlsx', 'whatweb', 'nuclei', 'ffuf', 'dirsearch',
        ]
        EXTENDED_SET = ['wafw00f', 'nikto', 'curl', 'curl_body_tech', 'gobuster', 'testssl', 'dig', 'gau', 'waybackurls']
        HEAVY_CONDITIONAL = {'sqlmap', 'wpscan'}  # amass removed — redundant with subfinder

        if not tools or set(tools) <= {'httpx', 'nuclei'}:
            tools = CORE_BASELINE + EXTENDED_SET + list(HEAVY_CONDITIONAL)
        tools = list(dict.fromkeys(tools))
        if 'nuclei' not in tools:
            tools.insert(0, 'nuclei')

        # Split into Phase-1 (always-run) and Phase-2 (conditionally-run) tools
        phase1_tools = [t for t in tools if t not in HEAVY_CONDITIONAL]
        phase2_candidates = [t for t in tools if t in HEAVY_CONDITIONAL]

        logger.info(
            f"🔧 HexStrike 2-Phase scan on {subdomain} — "
            f"Phase 1: {len(phase1_tools)} tools, Phase 2 candidates: {phase2_candidates} (IPs: {resolved_ips})"
        )

        results = {
            "subdomain": subdomain, "vulnerabilities": [], "ports": [], "open_ports": [],
            "technologies": [], "scan_completed": True,
            "httpx_status_code": 0, "httpx_content_length": 0, "httpx_title": "",
            "httpx_webserver": "", "httpx_tech": [], "httpx_tls_probe_status": False,
            "tool_outputs": {}, "dnsx_a": resolved_ips, "httpx_a": resolved_ips,
            "waf": "None", "response_headers": {},
        }
        if resolved_ips:
            results["location"] = _get_ip_geolocation(resolved_ips[0])

        # ═══════════════════════════════════════════════════════════════
        # PHASE 1 — CORE + EXTENDED (always run, gather intelligence)
        # ═══════════════════════════════════════════════════════════════
        tool_workers = 8
        if phase1_tools:
            with ThreadPoolExecutor(max_workers=min(tool_workers, len(phase1_tools))) as executor:
                futures = {executor.submit(_execute_tool_real, tool, subdomain): tool for tool in phase1_tools}
                for future in as_completed(futures):
                    tool = futures[future]
                    try:
                        tool_results = future.result()
                        _merge_scan_results(results, tool_results)
                    except Exception as e:
                        logger.error(f"❌ Phase 1 — {tool} failed on {subdomain}: {e}")

        # ═══════════════════════════════════════════════════════════════
        # PHASE 2 — HEAVY tools (smart-gated by Phase 1 intelligence)
        # ═══════════════════════════════════════════════════════════════
        phase2_tools = []

        # ── wpscan: only if WordPress detected by httpx/whatweb ──
        if 'wpscan' in phase2_candidates:
            all_tech = [str(t).lower() for t in
                        results.get("httpx_tech", []) + results.get("technologies", [])]
            wp_detected = any("wordpress" in t for t in all_tech)
            if wp_detected:
                phase2_tools.append('wpscan')
                logger.info(f"🎯 WordPress detected on {subdomain} — enabling wpscan")
            else:
                logger.info(f"⏭️ Skipping wpscan on {subdomain} — no WordPress detected")
                results["wpscan"] = {
                    "target": subdomain, "is_wordpress": False,
                    "skipped": True, "reason": "WordPress not detected by httpx/whatweb",
                    "scan_completed": True, "plugins": {}, "themes": {},
                    "users": [], "interesting_findings": [], "wp_version": None,
                }

        # ── sqlmap: only if parameterized URLs found by gau/waybackurls ──
        if 'sqlmap' in phase2_candidates:
            gau_params = results.get("gau", {}).get("param_urls", [])
            wb_params = results.get("waybackurls", {}).get("param_urls", [])
            has_params = bool(gau_params) or bool(wb_params)
            if has_params:
                phase2_tools.append('sqlmap')
                logger.info(
                    f"🎯 {len(gau_params) + len(wb_params)} parameterized URLs found on "
                    f"{subdomain} — enabling sqlmap"
                )
            else:
                logger.info(f"⏭️ Skipping sqlmap on {subdomain} — no parameterized URLs found")
                results["sqlmap"] = {
                    "target": subdomain, "injectable_params": [], "payloads": [],
                    "skipped": True, "reason": "No parameterized URLs found by gau/waybackurls",
                    "scan_completed": True,
                }

        # ── amass: REMOVED entirely — subdomain discovery is handled by subfinder ──
        # if 'amass' in phase2_candidates:
        #     logger.info(f"⏭️ Skipping amass on {subdomain} — subdomain discovery handled by subfinder")
        #     results["amass"] = {
        #         "subdomains": [], "total": 0,
        #         "skipped": True, "reason": "Subdomain discovery already handled by subfinder",
        #     }

        # Run gated Phase 2 tools
        if phase2_tools:
            logger.info(f"🔧 Phase 2: Running {phase2_tools} on {subdomain}")
            with ThreadPoolExecutor(max_workers=min(tool_workers, len(phase2_tools))) as executor:
                futures = {executor.submit(_execute_tool_real, tool, subdomain): tool for tool in phase2_tools}
                for future in as_completed(futures):
                    tool = futures[future]
                    try:
                        tool_results = future.result()
                        _merge_scan_results(results, tool_results)
                    except Exception as e:
                        logger.error(f"❌ Phase 2 — {tool} failed on {subdomain}: {e}")
        else:
            logger.info(f"⏭️ Phase 2: No heavy tools needed for {subdomain}")

        # Post-process: keep technology lists clean and frontend-safe.
        results["technologies"] = _sanitize_technology_entries(results.get("technologies", []))
        results["httpx_tech"] = _sanitize_technology_entries(results.get("httpx_tech", []))

        # Merge technologies into httpx_tech if httpx_tech is empty
        if not results["httpx_tech"] and results["technologies"]:
            results["httpx_tech"] = list(results["technologies"])
        elif results["technologies"]:
            merged = list(dict.fromkeys(results["httpx_tech"] + results["technologies"]))
            results["httpx_tech"] = merged
            results["technologies"] = merged

        # Deduplicate ports: prefer entries with known service names
        port_map = {}
        for p in results.get("ports", []):
            if isinstance(p, dict) and p.get("port"):
                port_num = p["port"]
                if port_num in port_map:
                    old_svc = port_map[port_num].get("service", "unknown")
                    new_svc = p.get("service", "unknown")
                    if old_svc in ("", "unknown") and new_svc not in ("", "unknown"):
                        port_map[port_num] = p
                else:
                    port_map[port_num] = p
        results["ports"] = sorted(port_map.values(), key=lambda x: x.get("port", 0))
        results["open_ports"] = sorted(port_map.keys())

        # Fix port 443 service: if still unknown and TLS detected, set to https
        for p in results["ports"]:
            if p.get("port") == 443 and p.get("service") in ("", "unknown"):
                if results.get("httpx_tls_probe_status"):
                    p["service"] = "https"

        # Final fix: ensure httpx_tls_probe_status reflects actual TLS data
        if not results.get("httpx_tls_probe_status"):
            if (results.get("httpx_tls_version") or results.get("httpx_tls_subject_cn")
                    or results.get("httpx_tls_issuer_cn") or results.get("httpx_tls_not_after")
                    or (isinstance(results.get("ssl_certificate"), dict) and results["ssl_certificate"].get("subject_cn"))):
                results["httpx_tls_probe_status"] = True

        # Python SSL fallback: if TLS cert details missing but port 443 open
        if not results.get("httpx_tls_subject_cn") and 443 in results.get("open_ports", []):
            py_cert = _fetch_ssl_cert_python(subdomain)
            if py_cert and py_cert.get("subject_cn"):
                logger.info(f"🔒 Python SSL fallback succeeded for {subdomain}")
                for src_key, dst_key in [
                    ("subject_cn", "httpx_tls_subject_cn"), ("issuer_cn", "httpx_tls_issuer_cn"),
                    ("not_before", "httpx_tls_not_before"), ("not_after", "httpx_tls_not_after"),
                    ("tls_version", "httpx_tls_version"), ("cipher", "httpx_tls_cipher"),
                    ("subject_an", "httpx_tls_subject_an"), ("issuer_org", "httpx_tls_issuer_org"),
                    ("fingerprint_hash", "httpx_tls_fingerprint_hash"),
                ]:
                    if py_cert.get(src_key) and not results.get(dst_key):
                        val = py_cert[src_key]
                        # issuer_org must be stored as a list for frontend
                        if src_key == "issuer_org" and isinstance(val, str):
                            val = [val]
                        results[dst_key] = val
                results["httpx_tls_probe_status"] = True
                if not results.get("ssl_certificate"):
                    results["ssl_certificate"] = {
                        "subject_cn": py_cert.get("subject_cn", ""),
                        "issuer_cn": py_cert.get("issuer_cn", ""),
                        "issuer_org": py_cert.get("issuer_org", ""),
                        "not_before": py_cert.get("not_before", ""),
                        "not_after": py_cert.get("not_after", ""),
                        "version": py_cert.get("tls_version", ""),
                        "dns_names": py_cert.get("subject_an") or [],
                        "fingerprint_hash": py_cert.get("fingerprint_hash") or {},
                    }

        real_vulns, info_findings = [], []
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

        all_cves = set(results.get("cves", []))
        for v in real_vulns:
            for c in v.get("cves", []):
                if c:
                    all_cves.add(c)
        results["cves"] = sorted(all_cves)
        results["total_cves"] = len(results["cves"])

        results["risk_analysis"] = _compute_risk_score(results)
        return jsonify(results)
    except Exception as e:
        logger.error(f"Scan endpoint error: {e}", exc_info=True)
        return jsonify({"error": str(e), "status": "error"}), 500


@app.route('/api/scan/batch', methods=['POST'])
def scan_batch():
    data = request.get_json()
    subdomains = data.get('subdomains', [])
    results = [{"subdomain": s, "vulnerabilities": [], "ports": [], "scan_completed": True} for s in subdomains]
    return jsonify({"total_scanned": len(subdomains), "results": results})


# ──────────────────────────────────────────────────────────────────────
# On-demand FFUF scan endpoint
# ──────────────────────────────────────────────────────────────────────
@app.route('/api/scan_ffuf', methods=['POST'])
def scan_ffuf_endpoint():
    """Run FFUF directory bruteforce on a single subdomain (on-demand)."""
    try:
        data = request.get_json()
        subdomain = (data.get('subdomain') or '').strip()
        if not subdomain:
            return jsonify({"error": "Missing 'subdomain' parameter"}), 400

        # Sanitize: only allow valid hostname chars
        if not all(c.isalnum() or c in '.-' for c in subdomain):
            return jsonify({"error": "Invalid subdomain format"}), 400

        # Build target URL(s)
        if subdomain.startswith('http://') or subdomain.startswith('https://'):
            target = subdomain
        else:
            target = f"https://{subdomain}"

        logger.info(f"🔍 On-demand FFUF scan requested for {subdomain}")
        ffuf_result = _run_ffuf(target)
        results = ffuf_result.get("results", [])

        return jsonify({
            "subdomain": subdomain,
            "ffuf": {"results": results},
            "ffuf_results": results,
            "count": len(results),
        })
    except Exception as e:
        logger.error(f"FFUF endpoint error: {e}", exc_info=True)
        return jsonify({"error": str(e), "ffuf": {"results": []}, "ffuf_results": []}), 500


# ──────────────────────────────────────────────────────────────────────
# On-demand Nuclei CVE scan endpoint
# ──────────────────────────────────────────────────────────────────────
@app.route('/api/scan_nuclei', methods=['POST'])
def scan_nuclei_endpoint():
    """Run Nuclei vulnerability scan on a single subdomain (on-demand)."""
    try:
        data = request.get_json()
        subdomain = (data.get('subdomain') or '').strip()
        if not subdomain:
            return jsonify({"error": "Missing 'subdomain' parameter"}), 400

        if not all(c.isalnum() or c in '.-' for c in subdomain):
            return jsonify({"error": "Invalid subdomain format"}), 400

        if subdomain.startswith('http://') or subdomain.startswith('https://'):
            target = subdomain
        else:
            target = f"https://{subdomain}"

        logger.info(f"🔍 On-demand Nuclei scan requested for {subdomain}")
        nuclei_result = _run_nuclei(target)
        vulnerabilities = nuclei_result.get("vulnerabilities", [])

        # Extract CVEs from vulnerabilities
        all_cves = set()
        for vuln in vulnerabilities:
            for cve in vuln.get("cves", []):
                if cve:
                    all_cves.add(cve)

        return jsonify({
            "subdomain": subdomain,
            "vulnerabilities": vulnerabilities,
            "cves": sorted(all_cves),
            "total_cves": len(all_cves),
            "count": len(vulnerabilities),
        })
    except Exception as e:
        logger.error(f"Nuclei endpoint error: {e}", exc_info=True)
        return jsonify({"error": str(e), "vulnerabilities": [], "cves": []}), 500


# ──────────────────────────────────────────────────────────────────────
# Subdomain Discovery endpoint
# ──────────────────────────────────────────────────────────────────────
@app.route('/api/discover/subdomains', methods=['POST'])
def discover_subdomains():
    data = request.get_json()
    domain = (data.get('domain') or '').strip()
    if not domain or not all(c.isalnum() or c in '.-' for c in domain):
        return jsonify({"error": "Invalid domain format"}), 400
    logger.info(f"🔍 HexStrike discovering subdomains for {domain}")

    all_subdomains = set()
    all_subdomains.add(domain)

    try:
        subfinder_result = _run_subfinder_aggressive(domain)
        discovered = subfinder_result.get('subdomains', [])

        # amass removed — redundant with subfinder for subdomain discovery
        # amass_result = _run_amass_passive(domain)
        # amass_discovered = amass_result.get('subdomains', [])

        for sub in discovered:
            if sub and sub.strip() and sub != domain:
                clean_sub = sub.strip()
                if clean_sub.endswith(domain) or clean_sub == domain:
                    all_subdomains.add(clean_sub)

        wordlist_path = "/app/tools/wordlists/common.txt"
        expansion_limit = 500
        expansion = _expand_with_wordlist_dnsx_httpx(domain, wordlist_path, expansion_limit, validate_httpx=False)
        for sub in expansion:
            all_subdomains.add(sub)

        common_subs = ['www', 'mail', 'ftp', 'admin', 'test', 'dev', 'staging', 'api', 'cdn', 'blog']
        for prefix in common_subs:
            all_subdomains.add(f"{prefix}.{domain}")

        # DNS-validate all candidates: only return subdomains that actually resolve
        candidates = list(all_subdomains)[:200]
        logger.info(f"🔍 Validating {len(candidates)} subdomain candidates with DNS...")
        validated = set()
        validated.add(domain)  # always include the main domain

        # Batch DNS check via dnsx
        dnsx_result = _run_dnsx(candidates)
        resolved_hosts = dnsx_result.get("resolved_hosts", [])
        if resolved_hosts:
            for host in resolved_hosts:
                if host and host.strip():
                    validated.add(host.strip())

        # Fallback: check individual resolution for candidates not covered by dnsx
        if len(validated) <= 1:
            # dnsx batch failed, fall back to socket resolution per candidate
            for sub in candidates:
                try:
                    socket.getaddrinfo(sub, None, socket.AF_INET)
                    validated.add(sub)
                except Exception:
                    pass
        else:
            # Also socket-check the main domain and any subfinder results
            for sub in discovered:
                sub = sub.strip()
                if sub and sub not in validated:
                    try:
                        socket.getaddrinfo(sub, None, socket.AF_INET)
                        validated.add(sub)
                    except Exception:
                        pass

        final_subdomains = list(validated)[:150]
        logger.info(f"✅ {len(final_subdomains)} valid subdomains (from {len(candidates)} candidates)")
        return jsonify({
            "domain": domain, "subdomains": final_subdomains,
            "total_found": len(final_subdomains),
            "discovery_completed": True,
            "discovery_method": "unified-comprehensive-validated"
        })
    except Exception as e:
        logger.error(f"Subdomain discovery failed: {e}")
        return jsonify({
            "domain": domain, "subdomains": [domain], "total_found": 1,
            "discovery_completed": False, "error": str(e)
        })


# ══════════════════════════════════════════════════════════════════════
# INDIVIDUAL TOOL RUNNERS
# ══════════════════════════════════════════════════════════════════════

def _execute_tool_real(tool: str, subdomain: str) -> dict:
    target = _detect_target_url(subdomain)
    try:
        dispatch = {
            "httpx": lambda: _run_httpx(subdomain, target),
            "nuclei": lambda: _run_nuclei(target),
            "subfinder": lambda: _run_subfinder_aggressive(subdomain),
            "dnsx": lambda: _run_dnsx([subdomain]),
            "nmap": lambda: _run_nmap(subdomain),
            "masscan": lambda: _run_masscan(subdomain),
            "naabu": lambda: _run_naabu(subdomain),
            "whatweb": lambda: _run_whatweb(target),
            "tlsx": lambda: _run_tlsx(subdomain),
            "ffuf": lambda: _run_ffuf(target),
            "dirsearch": lambda: _run_dirsearch(target),
            "nikto": lambda: _run_nikto(target),
            "testssl": lambda: _run_testssl(subdomain),
            "wafw00f": lambda: _run_wafw00f(target),
            "curl": lambda: _run_curl_headers(target, subdomain),
            "curl_body_tech": lambda: _run_curl_body_tech(target),
            "gobuster": lambda: _run_gobuster(target),
            "dig": lambda: _run_dig(subdomain),
            "sqlmap": lambda: _run_sqlmap(target),
            "wpscan": lambda: _run_wpscan(target),
            "gau": lambda: _run_gau(subdomain),
            "waybackurls": lambda: _run_waybackurls(subdomain),
            # "amass": lambda: _run_amass_passive(subdomain),  # REMOVED — redundant with subfinder
        }
        if tool in dispatch:
            return dispatch[tool]()

        command = _generate_tool_command(tool, target, subdomain, {})
        timeout_seconds = 180 if tool in ("sqlmap", "wpscan") else 90
        result = subprocess.run(shlex.split(command), capture_output=True, text=True, timeout=timeout_seconds)
        return {
            "tool": tool, "output": result.stdout, "error": result.stderr,
            "returncode": result.returncode,
            "findings": _summarize_generic_output(tool, result.stdout),
            "raw_output": _truncate_output(result.stdout)
        }
    except Exception as e:
        logger.error(f"Tool {tool} execution failed: {e}")
        return {"tool": tool, "error": str(e)}


# ── httpx ──────────────────────────────────────────────────────────────
def _run_httpx(subdomain: str, target: str) -> dict:
    try:
        httpx_path = _resolve_tool_path("httpx")
        result = subprocess.run(
            [httpx_path, "-silent", "-json", "-tls-probe", "-title", "-status-code",
             "-tech-detect", "-web-server", "-content-length", "-ip", "-cname",
             "-cdn", "-follow-redirects", "-timeout", "20"],
            input=subdomain + "\n",
            capture_output=True, text=True, timeout=60
        )

        if result.returncode == 0 and result.stdout.strip():
            records = []
            for line in result.stdout.strip().splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

            if records:
                httpx_data = records[0] if isinstance(records[0], dict) else {}
                all_tech = set()
                best_tls = {}
                for rec in records:
                    if isinstance(rec, dict):
                        all_tech.update(rec.get("tech", []) or [])
                        rec_tls = rec.get("tls", {})
                        if isinstance(rec_tls, dict) and rec_tls.get("subject_cn") and not best_tls.get("subject_cn"):
                            best_tls = rec_tls
                        if rec.get("status_code", 0) >= 200 and rec.get("status_code", 0) < 400:
                            if httpx_data.get("status_code", 0) == 0 or rec != records[0]:
                                httpx_data = rec

                tls_data = best_tls if best_tls else (httpx_data.get("tls", {}) if isinstance(httpx_data.get("tls"), dict) else {})
                ip_addr = httpx_data.get("ip", "")
                fingerprint_data = tls_data.get("fingerprint_hash", {}) if isinstance(tls_data.get("fingerprint_hash"), dict) else {}
                has_valid_tls = tls_data.get("probe_status", False) or bool(tls_data.get("subject_cn"))
                tech_list = list(all_tech) if all_tech else (httpx_data.get("tech", []) or [])

                # Extract response headers from httpx JSON
                resp_headers = {}
                raw_header = httpx_data.get("header", httpx_data.get("response_header", ""))
                if isinstance(raw_header, dict):
                    resp_headers = raw_header
                elif isinstance(raw_header, str) and raw_header:
                    for hline in raw_header.split('\n'):
                        if ':' in hline:
                            hk, _, hv = hline.partition(':')
                            hk = hk.strip()
                            hv = hv.strip()
                            if hk and hv:
                                resp_headers[hk.lower()] = hv

                tls_not_before = tls_data.get("not_before") or tls_data.get("notbefore") or ""
                tls_not_after = tls_data.get("not_after") or tls_data.get("notafter") or ""
                tls_subject_cn = tls_data.get("subject_cn") or tls_data.get("subject") or ""
                tls_issuer_cn = tls_data.get("issuer_cn") or tls_data.get("issuer") or ""

                return {
                    "tool": "httpx",
                    "status_code": httpx_data.get("status_code", 0),
                    "content_length": httpx_data.get("content_length", 0),
                    "title": httpx_data.get("title", ""),
                    "webserver": httpx_data.get("webserver", ""),
                    "technologies": tech_list,
                    "httpx_a": [ip_addr] if ip_addr else [],
                    "httpx_tech": tech_list,
                    "tls": has_valid_tls,
                    "httpx_tls_probe_status": has_valid_tls,
                    "tls_details": tls_data,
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
                    "response_headers": resp_headers,
                    "location": _get_ip_geolocation(httpx_data.get("ip")) if httpx_data.get("ip") else {},
                    "raw_output": _truncate_output(result.stdout)
                }

        return _fallback_http_check(target)
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        logger.warning(f"httpx execution failed/timeout for {subdomain}: {e}")
        return _fallback_http_check(target)


# ── nuclei ─────────────────────────────────────────────────────────────
def _run_nuclei(target: str) -> dict:
    try:
        nuclei_path = _resolve_tool_path("nuclei")
        vulnerabilities = []
        seen_findings = set()
        raw_outputs = []
        executed_profiles = []
        completed_runs = 0
        timed_out_runs = 0

        def _collect_nuclei_findings(output_text: str, default_target: str):
            for line in output_text.splitlines():
                line = line.strip()
                if not line or not line.startswith("{"):
                    continue
                try:
                    vuln_data = json.loads(line)

                    if "template-id" not in vuln_data and "info" not in vuln_data:
                        continue

                    info = vuln_data.get("info", {})
                    classification = info.get("classification", {})

                    cves = []
                    for cve_key in ("cve-id", "cve"):
                        cve_val = classification.get(cve_key)
                        if isinstance(cve_val, list):
                            cves.extend(c for c in cve_val if c)
                        elif isinstance(cve_val, str) and cve_val:
                            cves.append(cve_val)

                    for tag in info.get("tags", []) or []:
                        if isinstance(tag, str) and tag.upper().startswith("CVE-"):
                            cves.append(tag.upper())

                    cvss_score = classification.get("cvss-score") or classification.get("cvss_score")
                    cvss_metrics = classification.get("cvss-metrics") or classification.get("cvss_metrics") or ""

                    references = info.get("reference", []) or []
                    if isinstance(references, str):
                        references = [references]

                    name = vuln_data.get("template-id", "Unknown Vulnerability")
                    matched_at = vuln_data.get("matched-at", default_target)
                    finding_key = (name, matched_at, vuln_data.get("matcher-name", ""))
                    if finding_key in seen_findings:
                        continue
                    seen_findings.add(finding_key)

                    vuln_entry = {
                        "name": name,
                        "severity": (info.get("severity") or "unknown").lower(),
                        "tool": "nuclei",
                        "description": info.get("description") or info.get("name") or "Nuclei vulnerability detected",
                        "matched_at": matched_at,
                        "cves": sorted(set(cves)),
                        "matcher_name": vuln_data.get("matcher-name", ""),
                        "type": vuln_data.get("type", ""),
                    }
                    if cvss_score:
                        vuln_entry["cvss_score"] = cvss_score
                    if cvss_metrics:
                        vuln_entry["cvss_metrics"] = cvss_metrics
                    if references:
                        vuln_entry["references"] = references[:10]

                    vulnerabilities.append(vuln_entry)
                except json.JSONDecodeError:
                    continue

        # Keep nuclei scan deterministic and fast: prefer HTTPS endpoint only.
        if target.startswith("http://"):
            scan_targets = ["https://" + target[len("http://"):]]
        else:
            scan_targets = [target]

        templates_dir = "/root/nuclei-templates"
        base_cmd = [
            nuclei_path,
            "-severity", "critical,high,medium,low",
            "-silent", "-jsonl",
            "-timeout", "6",
            "-retries", "0",
            "-rl", "100",
            "-c", "20",
            "-bulk-size", "20",
            "-project",
            "-mhe", "15",
        ]
        if os.path.isdir(templates_dir):
            base_cmd.extend(["-t", templates_dir])

        # Single genuine profile: run automatic nuclei scan once per target without hardcoded fallback paths.
        scan_profiles = [
            {
                "name": "auto-fast",
                "extra": ["-as", "-pt", "http,dns,ssl", "-etags", "dos,fuzz,bruteforce,intrusive"],
                "timeout": 180,
            },
        ]

        for scan_target in list(dict.fromkeys(scan_targets)):
            for profile in scan_profiles:
                profile_cmd = [
                    *base_cmd,
                    "-u", scan_target,
                    *profile["extra"],
                ]
                executed_profiles.append(f"{scan_target}:{profile['name']}")
                profile_timed_out = False
                findings_before = len(vulnerabilities)
                logger.info(f"🧪 Nuclei run start: target={scan_target}, profile={profile['name']}")
                try:
                    result = subprocess.run(
                        profile_cmd,
                        capture_output=True,
                        text=True,
                        timeout=profile["timeout"]
                    )
                    completed_runs += 1

                    combined_output = (result.stdout or "").strip()
                    if result.stderr:
                        combined_output = (combined_output + "\n" + result.stderr.strip()).strip()
                    if combined_output:
                        raw_outputs.append(f"[{profile['name']}]\n{combined_output}")
                    else:
                        raw_outputs.append(f"[{profile['name']}] completed with no findings output")

                    _collect_nuclei_findings(combined_output, scan_target)
                    findings_after = len(vulnerabilities)
                    profile_findings = max(0, findings_after - findings_before)
                    logger.info(
                        f"✅ Nuclei run complete: target={scan_target}, profile={profile['name']}, "
                        f"findings={profile_findings}, output_lines={len(combined_output.splitlines()) if combined_output else 0}"
                    )
                except subprocess.TimeoutExpired:
                    profile_timed_out = True
                    timed_out_runs += 1
                    logger.warning(f"Nuclei timed out for {scan_target} ({profile['name']})")
                    raw_outputs.append(f"[{profile['name']}] timed out after {profile['timeout']}s")

                if vulnerabilities:
                    break

                if profile["name"] == "auto-fast" and not profile_timed_out:
                    break

            if vulnerabilities:
                break

        response = {
            "tool": "nuclei",
            "vulnerabilities": vulnerabilities,
            "raw_output": _truncate_output("\n\n".join(raw_outputs)),
            "execution": {
                "profiles": executed_profiles,
                "completed_runs": completed_runs,
                "timed_out_runs": timed_out_runs,
                "status": "matched" if vulnerabilities else ("completed-no-match" if completed_runs > 0 else "timeout")
            }
        }
        if not vulnerabilities and completed_runs == 0 and timed_out_runs > 0:
            response["error"] = "timeout"
        return response
    except subprocess.TimeoutExpired:
        logger.warning(f"Nuclei timed out for {target}")
        return {"tool": "nuclei", "vulnerabilities": [], "error": "timeout", "raw_output": "Nuclei process exceeded timeout window"}
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        logger.warning(f"Nuclei execution error for {target}: {e}")
        return {"tool": "nuclei", "vulnerabilities": []}


# ── subfinder ──────────────────────────────────────────────────────────
def _run_subfinder_aggressive(domain: str) -> dict:
    try:
        subfinder_path = "/app/tools/subfinder"
        cmd = [
            subfinder_path, "-d", domain, "-silent", "-all", "-recursive",
            "-t", "50", "-timeout", "60", "-max-time", "120"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        subdomains = []
        if result.returncode == 0 and result.stdout.strip():
            raw_subs = [sub.strip() for sub in result.stdout.strip().split('\n') if sub.strip()]
            for sub in raw_subs:
                if sub and ('.' in sub) and (domain in sub):
                    subdomains.append(sub)
        if not subdomains:
            basic_result = subprocess.run(
                [subfinder_path, "-d", domain, "-silent"],
                capture_output=True, text=True, timeout=120
            )
            if basic_result.returncode == 0 and basic_result.stdout.strip():
                subdomains = [sub.strip() for sub in basic_result.stdout.strip().split('\n') if sub.strip()]
        return {"tool": "subfinder", "subdomains": subdomains, "count": len(subdomains)}
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return {"tool": "subfinder", "subdomains": [], "count": 0}


# ── amass passive — REMOVED: redundant with subfinder for subdomain discovery ──
# def _run_amass_passive(domain: str) -> dict:
#     try:
#         amass_path = _resolve_tool_path("amass")
#         cmd = [amass_path, "enum", "-passive", "-d", domain, "-timeout", "5"]
#         result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
#         subdomains = []
#         if result.returncode == 0 and result.stdout.strip():
#             subdomains = [sub.strip() for sub in result.stdout.strip().split('\n') if sub.strip()]
#         return {"tool": "amass", "subdomains": subdomains, "count": len(subdomains)}
#     except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
#         return {"tool": "amass", "subdomains": [], "count": 0}


# ── dnsx ───────────────────────────────────────────────────────────────
def _run_dnsx(subdomains: list) -> dict:
    try:
        dnsx_path = "/app/tools/dnsx"
        input_data = "\n".join(subdomains)
        resolvers_file = _ensure_resolvers_file()
        cmd = [dnsx_path, "-silent", "-a", "-resp", "-json", "-r", resolvers_file, "-retry", "2", "-t", "100"]
        result = subprocess.run(cmd, input=input_data, capture_output=True, text=True, timeout=60)

        resolved_ips, dnsx_host, dnsx_all, dnsx_resolver = [], "", [], []
        dnsx_ttl, dnsx_status_code, dnsx_timestamp = None, "", ""
        dnsx_raw_resp = None
        resolved_hosts = []

        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().split('\n'):
                try:
                    data = json.loads(line)
                    if isinstance(data, dict):
                        original_status = data.get("status_code", "")
                        # Remove verbose/raw record lines from dnsx response payload.
                        data.pop("all", None)
                        if data.get("status_code") == "NOERROR":
                            data["status_code"] = ""
                    if dnsx_raw_resp is None:
                        dnsx_raw_resp = data
                    host_name = data.get("host", "")
                    dnsx_host = host_name
                    if host_name:
                        a_records = data.get("a", [])
                        if isinstance(a_records, list) and a_records:
                            resolved_ips.extend(a_records)
                            resolved_hosts.append(host_name)
                            ttl_val = data.get("ttl", "")
                            for ip in a_records:
                                dnsx_all.append(f"{host_name}\t{ttl_val}\tIN\tA\t{ip}")
                        elif original_status == "NOERROR":
                            resolved_hosts.append(host_name)
                        aaaa_records = data.get("aaaa", [])
                        if isinstance(aaaa_records, list) and aaaa_records:
                            ttl_val = data.get("ttl", "")
                            for ip6 in aaaa_records:
                                dnsx_all.append(f"{host_name}\t{ttl_val}\tIN\tAAAA\t{ip6}")
                    if "resolver" in data:
                        dnsx_resolver = data["resolver"] if isinstance(data["resolver"], list) else [data["resolver"]]
                    if "status_code" in data:
                        dnsx_status_code = data["status_code"]
                    if "ttl" in data:
                        dnsx_ttl = data["ttl"]
                    if "timestamp" in data:
                        dnsx_timestamp = data["timestamp"]
                    # Keep only useful compact DNS lines for UI; drop raw dig-style noise.
                    # Do not expose raw JSON line to UI; it may include raw DNS records in nested fields.
                except json.JSONDecodeError:
                    parts = line.split()
                    if len(parts) >= 2:
                        dnsx_host = parts[0].strip()
                        ips = re.findall(r'\[(\d+\.\d+\.\d+\.\d+)\]', line)
                        if ips:
                            resolved_ips.extend(ips)
                            resolved_hosts.append(dnsx_host)
                        # Ignore raw DNS records and pseudo section lines in dnsx_all.
                        if line and not line.startswith(";;") and not line.lstrip().startswith(";") and "\tIN\t" not in line:
                            dnsx_all.append(line)

        # NOERROR on resolved host is expected success; keep UI clean by omitting it.
        if dnsx_status_code == "NOERROR" and resolved_ips:
            dnsx_status_code = ""

        return {
            "tool": "dnsx", "resolved": list(set(resolved_ips)),
            "resolved_hosts": list(dict.fromkeys(resolved_hosts)),
            "count": len(set(resolved_ips)),
            "dnsx_a": list(set(resolved_ips)),
            "dnsx_host": dnsx_host or (subdomains[0] if subdomains else ""),
            "dnsx_status_code": dnsx_status_code, "dnsx_ttl": dnsx_ttl,
            "dnsx_resolver": dnsx_resolver, "dnsx_timestamp": dnsx_timestamp,
            "dnsx_raw_resp": dnsx_raw_resp, "dnsx_all": dnsx_all[:10]
        }
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError):
        return {
            "tool": "dnsx", "resolved": [], "resolved_hosts": [], "count": 0,
            "dnsx_a": [], "dnsx_host": subdomains[0] if subdomains else "",
            "dnsx_status_code": "", "dnsx_ttl": None, "dnsx_resolver": [],
            "dnsx_timestamp": "", "dnsx_raw_resp": None, "dnsx_all": []
        }


# ── nmap ───────────────────────────────────────────────────────────────
def _run_nmap(subdomain: str) -> dict:
    try:
        nmap_path = _resolve_tool_path("nmap")
        result = subprocess.run(
            [nmap_path, "-Pn", "-sV", "--top-ports", "1000", "--open", "-T4",
             "--reason", "--max-retries", "2", "--host-timeout", "80s", subdomain],
            capture_output=True, text=True, timeout=90
        )

        ports, technologies = [], []
        ttl, os_guess = None, ""

        if result.returncode == 0 and result.stdout:
            for line in result.stdout.split('\n'):
                if "ttl" in line.lower() and ttl is None:
                    ttl_match = re.search(r"ttl\s*(\d+)", line, re.IGNORECASE)
                    if ttl_match:
                        ttl = int(ttl_match.group(1))
                if "OS details:" in line or "Running:" in line:
                    os_val = line.split(":", 1)[-1].strip()
                    if os_val:
                        os_guess = os_val
                        technologies.append(os_val)
                if '/tcp' in line and 'open' in line:
                    parts = line.strip().split()
                    if len(parts) >= 3:
                        port_info = parts[0].split('/')
                        if len(port_info) >= 2 and port_info[0].isdigit():
                            service = parts[2] if len(parts) > 2 else "unknown"
                            version = " ".join(parts[3:]) if len(parts) > 3 else ""
                            ports.append({
                                "port": int(port_info[0]), "protocol": port_info[1],
                                "state": "open", "service": service, "version": version
                            })
                            if version:
                                technologies.append(f"{service}/{version}".strip())
                            elif service and service != "unknown":
                                technologies.append(service)
                if '/udp' in line and 'open' in line:
                    parts = line.strip().split()
                    if len(parts) >= 3:
                        port_info = parts[0].split('/')
                        if len(port_info) >= 2 and port_info[0].isdigit():
                            ports.append({
                                "port": int(port_info[0]), "protocol": "udp",
                                "state": "open", "service": parts[2] if len(parts) > 2 else "unknown",
                                "version": " ".join(parts[3:]) if len(parts) > 3 else ""
                            })

        technologies = list(dict.fromkeys(t for t in technologies if t and t != "unknown"))
        return {
            "tool": "nmap", "ports": ports, "technologies": technologies,
            "ttl": ttl, "os_guess": os_guess, "raw_output": _truncate_output(result.stdout)
        }
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {"tool": "nmap", "ports": [], "technologies": []}


# ── masscan ────────────────────────────────────────────────────────────
def _run_masscan(subdomain: str) -> dict:
    try:
        masscan_path = _resolve_tool_path("masscan")
        ips = _resolve_ips(subdomain)
        if not ips:
            return {"tool": "masscan", "ports": []}
        ports, raw_chunks = [], []
        for ip in ips:
            result = subprocess.run(
                [masscan_path, ip, "-p1-5000,8000,8080,8443,9000", "--rate=1000", "--wait=3"],
                capture_output=True, text=True, timeout=150
            )
            raw_chunks.append(result.stdout)
            if result.returncode == 0 and result.stdout.strip():
                for line in result.stdout.splitlines():
                    if "Discovered open port" in line:
                        parts = line.strip().split()
                        try:
                            port_proto = parts[3]
                            port, proto = port_proto.split("/")
                            ports.append({"port": int(port), "protocol": proto, "state": "open", "service": "unknown"})
                        except (IndexError, ValueError):
                            continue
        return {"tool": "masscan", "ports": ports, "raw_output": _truncate_output("\n".join(raw_chunks))}
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {"tool": "masscan", "ports": []}


# ── naabu ──────────────────────────────────────────────────────────────
def _run_naabu(subdomain: str) -> dict:
    try:
        naabu_path = _resolve_tool_path("naabu")
        result = subprocess.run(
            [naabu_path, "-host", subdomain, "-top-ports", "1000", "-rate", "1000",
             "-retries", "2", "-json", "-silent"],
            capture_output=True, text=True, timeout=90
        )
        ports, seen_ports = [], set()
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
                        ports.append({"port": port, "protocol": data.get("protocol", "tcp"), "state": "open", "service": "unknown"})
                except json.JSONDecodeError:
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
        return {"tool": "naabu", "ports": ports, "raw_output": _truncate_output(result.stdout)}
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {"tool": "naabu", "ports": []}


# ── whatweb ────────────────────────────────────────────────────────────
def _run_whatweb(target: str) -> dict:
    try:
        whatweb_path = _resolve_tool_path("whatweb")
        result = subprocess.run(
            [whatweb_path, "--no-errors", "-a", "3", "--log-json=-", target],
            capture_output=True, text=True, timeout=60
        )
        technologies, plugins = [], {}

        if result.returncode == 0 and result.stdout.strip():
            parsed_json = False
            try:
                records = json.loads(result.stdout.strip())
                if isinstance(records, list):
                    for rec in records:
                        if not isinstance(rec, dict):
                            continue
                        for plugin_name, plugin_data in rec.get("plugins", {}).items():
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

            if not parsed_json:
                output = result.stdout.strip()
                matches = re.findall(r'([A-Za-z][A-Za-z0-9_./-]*?)\[([^\]]*)\]', output)
                for name, value in matches:
                    if name in ("Country", "IP"):
                        continue
                    plugins[name] = {"string": [value]} if value else {}
                    if value and value != name:
                        technologies.append(f"{name} {value}")
                    else:
                        technologies.append(name)
                bare = re.findall(r',\s*([A-Za-z][A-Za-z0-9_.-]+)(?=\s*,|\s*$)', output)
                for name in bare:
                    if name not in plugins and name not in ("OK", "Redirect"):
                        technologies.append(name)
                        plugins[name] = {}

        technologies = list(dict.fromkeys(t for t in technologies if t and len(t) > 1))
        return {"tool": "whatweb", "technologies": technologies, "plugins": plugins, "raw_output": _truncate_output(result.stdout)}
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {"tool": "whatweb", "technologies": [], "plugins": {}}


# ── tlsx ───────────────────────────────────────────────────────────────
def _run_tlsx(subdomain: str) -> dict:
    try:
        tlsx_path = _resolve_tool_path("tlsx")
        echo_proc = subprocess.Popen(
            ["echo", subdomain], stdout=subprocess.PIPE, text=True
        )
        result = subprocess.run(
            [tlsx_path, "-silent", "-json", "-resp-only", "-tls-version", "-cipher",
             "-hash", "md5,sha1,sha256", "-subject-cn", "-subject-an",
             "-issuer-cn", "-issuer-org", "-not-before", "-not-after",
             "-wildcard-cert", "-timeout", "15"],
            stdin=echo_proc.stdout, capture_output=True, text=True, timeout=45
        )
        echo_proc.stdout.close()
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
            echo_proc2 = subprocess.Popen(
                ["echo", subdomain], stdout=subprocess.PIPE, text=True
            )
            result2 = subprocess.run(
                [tlsx_path, "-silent", "-json", "-timeout", "15"],
                stdin=echo_proc2.stdout, capture_output=True, text=True, timeout=30
            )
            echo_proc2.stdout.close()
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

        fingerprint = tls_data.get("fingerprint_hash", {}) if isinstance(tls_data.get("fingerprint_hash"), dict) else {}
        return {
            "tool": "tlsx", "tls": tls_data,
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
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {"tool": "tlsx", "tls": {}}


# ── ffuf ───────────────────────────────────────────────────────────────
def _run_ffuf(target: str) -> dict:
    try:
        ffuf_path = _resolve_tool_path("ffuf")
        wordlist = _resolve_wordlist_path()
        if not wordlist:
            return {"tool": "ffuf", "results": [], "error": "wordlist not found"}

        urls_to_try = [target]
        if target.startswith("https://"):
            urls_to_try.append(target.replace("https://", "http://", 1))
        elif target.startswith("http://"):
            urls_to_try.append(target.replace("http://", "https://", 1))

        results = []
        for url in urls_to_try:
            output_file = f"/tmp/ffuf_{abs(hash(url))}.json"
            try:
                subprocess.run(
                    [ffuf_path, "-u", f"{url}/FUZZ", "-w", wordlist, "-of", "json",
                     "-o", output_file, "-mc", "200,204,301,302,307,401,403,405",
                     "-t", "30", "-timeout", "8", "-ac", "-s"],
                    capture_output=True, text=True, timeout=90
                )
            except subprocess.TimeoutExpired:
                try:
                    if os.path.exists(output_file):
                        os.remove(output_file)
                except OSError:
                    pass
                continue

            if os.path.exists(output_file):
                try:
                    with open(output_file, "r", encoding="utf-8", errors="ignore") as handle:
                        data = json.load(handle)
                        for item in data.get("results", []) or []:
                            results.append({
                                "url": item.get("url", ""), "status": item.get("status", 0),
                                "length": item.get("length", 0), "words": item.get("words", 0),
                                "lines": item.get("lines", 0),
                                "path": (item.get("url", "").split("/", 3)[-1] if "/" in item.get("url", "")
                                         else item.get("input", {}).get("FUZZ", ""))
                            })
                except (json.JSONDecodeError, Exception):
                    pass
                try:
                    os.remove(output_file)
                except OSError:
                    pass
            if results:
                break

        return {"tool": "ffuf", "results": results, "count": len(results)}
    except Exception as e:
        return {"tool": "ffuf", "results": [], "error": str(e)}


# ── dirsearch ──────────────────────────────────────────────────────────
def _run_dirsearch(target: str) -> dict:
    try:
        dirsearch_path = _resolve_tool_path("dirsearch")
        wordlist = _resolve_wordlist_path()
        if not wordlist:
            return {"tool": "dirsearch", "results": [], "error": "wordlist not found"}
        output_file = f"/tmp/dirsearch_{abs(hash(target))}.json"
        subprocess.run(
            [dirsearch_path, "-u", target, "-w", wordlist, "-t", "30", "-q",
             "--timeout=10", "--format=json", f"--output={output_file}"],
            capture_output=True, text=True, timeout=180
        )
        results = []
        if os.path.exists(output_file):
            with open(output_file, "r", encoding="utf-8", errors="ignore") as handle:
                data = json.load(handle)
                for item in data.get("results", []) or []:
                    results.append({
                        "url": item.get("url"), "status": item.get("status"),
                        "length": item.get("length"), "redirect": item.get("redirect")
                    })
            try:
                os.remove(output_file)
            except OSError:
                pass
        return {"tool": "dirsearch", "results": results}
    except Exception as e:
        return {"tool": "dirsearch", "results": [], "error": str(e)}


# ── nikto ──────────────────────────────────────────────────────────────
def _run_nikto(target: str) -> dict:
    try:
        nikto_path = _resolve_tool_path("nikto")
        json_file = f"/tmp/nikto_{abs(hash(target))}.json"
        result = subprocess.run(
            [nikto_path, "-h", target, "-Tuning", "123456789", "-timeout", "20",
             "-maxtime", "90", "-nointeractive", "-Format", "json", "-output", json_file],
            capture_output=True, text=True, timeout=120
        )
        vulnerabilities, technologies = [], []

        if os.path.exists(json_file):
            try:
                with open(json_file, "r", encoding="utf-8", errors="ignore") as handle:
                    data = json.load(handle)
                    for vuln in (data.get("vulnerabilities", []) or []):
                        msg = vuln.get("msg", "") or vuln.get("description", "")
                        cves = re.findall(r'CVE-\d{4}-\d{4,7}', str(vuln), re.IGNORECASE)
                        vulnerabilities.append({
                            "name": f"Nikto: {msg[:80]}", "severity": "medium", "tool": "nikto",
                            "description": msg[:300], "matched_at": target,
                            "cves": sorted(set(c.upper() for c in cves))
                        })
                os.remove(json_file)
            except Exception:
                pass

        if not vulnerabilities and result.stdout:
            for line in result.stdout.split('\n'):
                line = line.strip()
                if not line.startswith("+") or len(line) < 8:
                    continue
                content = line.lstrip("+ ").strip()
                if not content or content.startswith("-") or "items checked" in content.lower():
                    continue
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
                        "name": f"Nikto: {content[:80]}", "severity": severity, "tool": "nikto",
                        "description": content[:300], "matched_at": target,
                        "cves": sorted(set(c.upper() for c in cves))
                    })

        return {"tool": "nikto", "vulnerabilities": vulnerabilities, "technologies": technologies, "raw_output": _truncate_output(result.stdout)}
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {"tool": "nikto", "vulnerabilities": [], "technologies": []}


# ── testssl ────────────────────────────────────────────────────────────
def _run_testssl(subdomain: str) -> dict:
    try:
        json_file = f"/tmp/testssl_{abs(hash(subdomain))}.json"
        result = subprocess.run(
            ["testssl.sh", "--jsonfile", json_file, "--quiet", "--color", "0", subdomain],
            capture_output=True, text=True, timeout=180
        )
        vulnerabilities = []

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
                                    "name": f"SSL: {eid}", "severity": sev.lower(), "tool": "testssl",
                                    "description": finding[:300], "matched_at": subdomain,
                                    "cves": sorted(set(c.upper() for c in cves))
                                })
                os.remove(json_file)
            except Exception:
                pass

        if not vulnerabilities and result.stdout:
            for line in result.stdout.split('\n'):
                if any(vuln in line.lower() for vuln in ["vulnerable", "weak", "insecure", "deprecated"]):
                    if "NOT vulnerable" in line or "not affected" in line.lower():
                        continue
                    severity = "high" if "vulnerable" in line.lower() else "medium"
                    cves = re.findall(r'CVE-\d{4}-\d{4,7}', line, re.IGNORECASE)
                    vulnerabilities.append({
                        "name": "SSL/TLS Vulnerability", "severity": severity, "tool": "testssl",
                        "description": line.strip()[:300], "matched_at": subdomain,
                        "cves": sorted(set(c.upper() for c in cves))
                    })

        return {"tool": "testssl", "vulnerabilities": vulnerabilities, "raw_output": _truncate_output(result.stdout)}
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {"tool": "testssl", "vulnerabilities": []}


# ── wafw00f ────────────────────────────────────────────────────────────
def _run_wafw00f(target: str) -> dict:
    try:
        result = subprocess.run(
            ["wafw00f", target, "-o", "-", "-f", "json"],
            capture_output=True, text=True, timeout=60
        )
        waf_name, technologies = "", []

        if result.returncode == 0 and result.stdout.strip():
            try:
                data = json.loads(result.stdout.strip())
                if isinstance(data, list) and data:
                    waf_name = data[0].get("firewall", "") or data[0].get("waf", "")
                elif isinstance(data, dict):
                    waf_name = data.get("firewall", "") or data.get("waf", "")
            except (json.JSONDecodeError, TypeError):
                pass

        if not waf_name and result.stdout:
            for line in result.stdout.split('\n'):
                if "is behind" in line.lower():
                    parts = line.split("is behind")
                    if len(parts) > 1:
                        waf_name = parts[1].strip().rstrip(".")

        if waf_name and waf_name.lower() not in ("none", "generic", ""):
            technologies.append(f"WAF: {waf_name}")

        return {"tool": "wafw00f", "waf": waf_name, "technologies": technologies, "raw_output": _truncate_output(result.stdout)}
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {"tool": "wafw00f", "waf": "", "technologies": []}


# ── HTML body tech fingerprinting ──────────────────────────────────────
def _detect_techs_from_html(target: str) -> list:
    """Fetch HTML body and detect technologies from script/link/meta tags and content patterns."""
    try:
        result = subprocess.run(
            ["curl", "-s", "-L", "-m", "15", "-A",
             "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
             target],
            capture_output=True, text=True, timeout=25
        )
        if result.returncode != 0 or not result.stdout:
            return []

        html = result.stdout
        html_lower = html.lower()
        found = set()

        # ── CSS / JS library patterns ──
        patterns = {
            # Frameworks
            r'bootstrap[\./-](\d[\d.]*)': lambda m: f"Bootstrap:{m.group(1)}",
            r'jquery[\./-](\d[\d.]*)': lambda m: f"jQuery:{m.group(1)}",
            r'react[\./-](\d[\d.]*)': lambda m: f"React:{m.group(1)}",
            r'angular[\./@](\d[\d.]*)': lambda m: f"Angular:{m.group(1)}",
            r'vue[\./@](\d[\d.]*)': lambda m: f"Vue.js:{m.group(1)}",
            r'next[\./-](\d[\d.]*)': lambda m: f"Next.js:{m.group(1)}",
            r'tailwindcss[\./-](\d[\d.]*)': lambda m: f"Tailwind CSS:{m.group(1)}",
        }
        for pat, fmt in patterns.items():
            m = re.search(pat, html_lower)
            if m:
                found.add(fmt(m))

        # ── Keyword presence detection (no version) ──
        # Only match keywords inside <script src>, <link href>, or URL-like contexts to avoid false positives
        # Extract all src= and href= values for accurate matching
        asset_urls = " ".join(re.findall(r'(?:src|href)\s*=\s*["\']([^"\']+)', html, re.IGNORECASE))
        asset_lower = asset_urls.lower()

        # Safe keywords: these are distinctive enough to match in full HTML
        safe_keywords = [
            ("googletagmanager", "Google Tag Manager"),
            ("gtm.js", "Google Tag Manager"),
            ("google-analytics", "Google Analytics"),
            ("gtag", "Google Analytics"),
            ("recaptcha", "Google reCAPTCHA"),
            ("wp-content", "WordPress"),
            ("wp-includes", "WordPress"),
            ("font-awesome", "Font Awesome"),
            ("fontawesome", "Font Awesome"),
            ("firebase", "Firebase"),
            ("firebaseui", "Firebase UI"),
            ("socket.io", "Socket.IO"),
            ("cloudflare.com", "Cloudflare CDN"),
            ("shopify", "Shopify"),
            ("wix.com", "Wix"),
            ("squarespace", "Squarespace"),
            ("materialize", "Materialize CSS"),
            ("semantic-ui", "Semantic UI"),
            ("tailwindcss", "Tailwind CSS"),
            ("asp.net", "ASP.NET"),
            ("blazor", "Blazor"),
            ("__next", "Next.js"),
            ("__nuxt", "Nuxt.js"),
            ("lit-element", "Lit"),
        ]
        for keyword, tech_name in safe_keywords:
            if keyword in html_lower:
                if not any(t.startswith(tech_name) for t in found):
                    found.add(tech_name)

        # URL-only keywords: match only in src/href attributes to avoid false positives
        url_keywords = [
            ("bootstrap", "Bootstrap"),
            ("jquery", "jQuery"),
            ("react", "React"),
            ("angular", "Angular"),
            ("vue", "Vue.js"),
            ("next.js", "Next.js"),
            ("nuxt", "Nuxt.js"),
            ("svelte", "Svelte"),
            ("tailwind", "Tailwind CSS"),
            ("lodash", "Lodash"),
            ("moment.js", "Moment.js"),
            ("axios", "Axios"),
            ("d3.js", "D3.js"),
            ("chart.js", "Chart.js"),
            ("leaflet", "Leaflet"),
            ("mapbox", "Mapbox"),
            ("aws-sdk", "AWS SDK"),
            ("bulma", "Bulma CSS"),
            ("foundation.min", "Foundation"),
            ("alpine", "Alpine.js"),
            ("htmx", "HTMX"),
            ("ember", "Ember.js"),
            ("backbone", "Backbone.js"),
            ("knockout", "Knockout.js"),
            ("polymer", "Polymer"),
            ("stimulus", "Stimulus"),
            ("turbo", "Turbo"),
            ("gatsby", "Gatsby"),
            ("popper.js", "Popper.js"),
            ("three.js", "Three.js"),
            ("gsap", "GSAP"),
            ("swiper", "Swiper"),
            ("slick", "Slick"),
            ("owl.carousel", "Owl Carousel"),
            ("select2", "Select2"),
            ("datatables", "DataTables"),
            ("highcharts", "Highcharts"),
            ("echarts", "ECharts"),
            ("toastr", "Toastr"),
            ("sweetalert", "SweetAlert"),
        ]
        for keyword, tech_name in url_keywords:
            if keyword in asset_lower:
                if not any(t.startswith(tech_name) for t in found):
                    found.add(tech_name)

        # Detect CMS/framework from HTML patterns
        if "wordpress" in html_lower or re.search(r'<meta[^>]*wordpress', html, re.IGNORECASE):
            found.add("WordPress")
        if "joomla" in html_lower or re.search(r'<meta[^>]*joomla', html, re.IGNORECASE):
            found.add("Joomla")
        if "drupal" in html_lower or 'drupal.js' in asset_lower:
            found.add("Drupal")
        if re.search(r'data-django|csrfmiddlewaretoken', html_lower):
            found.add("Django")
        if re.search(r'laravel|csrf-token.*content=', html_lower) and 'laravel' in asset_lower:
            found.add("Laravel")
        if re.search(r'data-turbo|turbolinks', html_lower):
            found.add("Ruby on Rails")

        # ── Meta tag extraction ──
        # <meta name="generator" content="WordPress 6.0">
        gen_match = re.search(r'<meta[^>]*name=["\']generator["\'][^>]*content=["\']([^"\']+)', html, re.IGNORECASE)
        if gen_match:
            found.add(gen_match.group(1).strip())

        # ── Google Cloud headers in HTML (trace context etc.) ──
        if "x-cloud-trace-context" in html_lower or "google cloud" in html_lower:
            found.add("Google Cloud")
        if "google-cloud-trace" in html_lower or "cloud-trace" in html_lower:
            found.add("Google Cloud Trace")

        return list(found)
    except Exception:
        return []


# ── curl headers ───────────────────────────────────────────────────────
def _run_curl_headers(target: str, subdomain: str) -> dict:
    try:
        result = subprocess.run(
            ["curl", "-s", "-I", "-L", "-m", "15", target],
            capture_output=True, text=True, timeout=20
        )
        technologies, headers_dict = [], {}

        if result.returncode == 0 and result.stdout:
            for line in result.stdout.split('\n'):
                if ':' in line:
                    key, _, value = line.partition(':')
                    key = key.strip().lower()
                    value = value.strip()
                    if not key or not value:
                        continue
                    headers_dict[key] = value
                    if key == "x-powered-by" and value:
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
                    elif key == "alt-svc" and value:
                        if "h3" in value:
                            technologies.append("HTTP/3")
                    # Infrastructure / CDN / Cache detection from headers
                    elif key == "x-drupal-cache" or key == "x-drupal-dynamic-cache":
                        technologies.append("Drupal")
                    elif key == "x-shopify-stage":
                        technologies.append("Shopify")
                    elif key == "x-litespeed-cache":
                        technologies.append("LiteSpeed")
                    elif key == "x-varnish":
                        technologies.append("Varnish")
                    elif key == "x-amz-cf-id" or key == "x-amz-cf-pop":
                        technologies.append("Amazon CloudFront")
                    elif key == "x-azure-ref":
                        technologies.append("Microsoft Azure")
                    elif key == "x-cache" and value:
                        val_l = value.lower()
                        if "cloudfront" in val_l:
                            technologies.append("Amazon CloudFront")
                        elif "varnish" in val_l:
                            technologies.append("Varnish")
                    elif key == "via" and value:
                        val_l = value.lower()
                        if "cloudfront" in val_l:
                            technologies.append("Amazon CloudFront")
                        elif "varnish" in val_l:
                            technologies.append("Varnish")
                        elif "akamai" in val_l:
                            technologies.append("Akamai")
                    elif key == "x-cdn" and value:
                        technologies.append(f"CDN: {value}")
                    elif key == "server" and value:
                        # Extract server software version for richer tech info
                        sv = value.strip()
                        if "/" in sv:
                            technologies.append(sv)
                        # Detect cloud platforms from server header
                        svl = sv.lower()
                        if "cloudflare" in svl:
                            technologies.append("Cloudflare")
                        elif "gws" in svl:
                            technologies.append("Google Web Server")
                        elif "openresty" in svl:
                            technologies.append("OpenResty")
            technologies = list(dict.fromkeys(t for t in technologies if t))

        return {"tool": "curl", "technologies": technologies, "headers": headers_dict, "raw_output": _truncate_output(result.stdout)}
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {"tool": "curl", "technologies": [], "headers": {}}


def _run_curl_body_tech(target: str) -> dict:
    """Fetch HTML body and detect technologies — runs alongside curl headers."""
    techs = _detect_techs_from_html(target)
    return {"tool": "curl_body_tech", "technologies": techs}


# ── gobuster ───────────────────────────────────────────────────────────
def _run_gobuster(target: str) -> dict:
    try:
        gobuster_path = _resolve_tool_path("gobuster")
        wordlist = _resolve_wordlist_path()
        if not wordlist:
            return {"tool": "gobuster", "results": [], "vulnerabilities": [], "error": "wordlist not found"}
        result = subprocess.run(
            [gobuster_path, "dir", "-u", target, "-w", wordlist, "-t", "40",
             "-q", "--timeout", "10s", "-z", "--no-error"],
            capture_output=True, text=True, timeout=120
        )
        results, vulnerabilities = [], []
        if result.returncode == 0 and result.stdout.strip():
            for line in result.stdout.strip().splitlines():
                line = line.strip()
                path_match = re.match(r'^(/[^\s]*)\s+\(?Status:\s*(\d+)\)?', line)
                if not path_match:
                    path_match = re.match(r'^(/[^\s]*)\s+\[Status:\s*(\d+)', line)
                if path_match:
                    path = path_match.group(1)
                    status = int(path_match.group(2))
                    results.append({"path": path, "status": status})
                    if status in [401, 403]:
                        vulnerabilities.append({
                            "name": f"Protected Path ({status})", "severity": "medium", "tool": "gobuster",
                            "description": f"Discovered protected path: {path} (HTTP {status})",
                            "matched_at": f"{target}{path}", "cves": []
                        })
                    elif status in [200, 204]:
                        vulnerabilities.append({
                            "name": "Accessible Directory", "severity": "info", "tool": "gobuster",
                            "description": f"Found accessible directory: {path}",
                            "matched_at": f"{target}{path}", "cves": []
                        })
        return {"tool": "gobuster", "results": results, "vulnerabilities": vulnerabilities, "raw_output": _truncate_output(result.stdout)}
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return {"tool": "gobuster", "results": [], "vulnerabilities": []}


# ── dig (DNS records) ─────────────────────────────────────────────────
def _run_dig(subdomain: str) -> dict:
    try:
        record_types = ["A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA", "SRV", "CAA"]
        all_records = {}
        for rtype in record_types:
            try:
                result = subprocess.run(
                    ["dig", "+noall", "+answer", "+nocmd", subdomain, rtype],
                    capture_output=True, text=True, timeout=15
                )
                if result.returncode == 0 and result.stdout.strip():
                    entries = []
                    for line in result.stdout.strip().splitlines():
                        parts = line.split()
                        if len(parts) >= 5:
                            entries.append({
                                "name": parts[0].rstrip('.'),
                                "ttl": int(parts[1]) if parts[1].isdigit() else 0,
                                "class": parts[2],
                                "type": parts[3],
                                "value": " ".join(parts[4:]).rstrip('.')
                            })
                    if entries:
                        all_records[rtype] = entries
            except subprocess.TimeoutExpired:
                continue

        # Build vulnerabilities from findings
        vulnerabilities = []
        if "TXT" in all_records:
            has_spf = any("v=spf" in r["value"].lower() for r in all_records["TXT"])
            has_dmarc = any("v=dmarc" in r["value"].lower() for r in all_records["TXT"])
            if not has_spf:
                vulnerabilities.append({
                    "name": "Missing SPF Record", "severity": "medium", "tool": "dig",
                    "description": "No SPF record found — domain may be vulnerable to email spoofing", "cves": []
                })
            if not has_dmarc:
                vulnerabilities.append({
                    "name": "Missing DMARC Record", "severity": "medium", "tool": "dig",
                    "description": "No DMARC record found — email authentication not enforced", "cves": []
                })
        if "CAA" not in all_records:
            vulnerabilities.append({
                "name": "Missing CAA Record", "severity": "low", "tool": "dig",
                "description": "No CAA record — any CA can issue certificates for this domain", "cves": []
            })

        total_records = sum(len(v) for v in all_records.values())
        return {
            "tool": "dig", "records": all_records, "total_records": total_records,
            "record_types_found": list(all_records.keys()),
            "vulnerabilities": vulnerabilities
        }
    except Exception as e:
        logger.error(f"dig failed: {e}")
        return {"tool": "dig", "records": {}, "total_records": 0, "record_types_found": [], "vulnerabilities": []}


# ── sqlmap (SQL injection detection) ──────────────────────────────────
def _run_sqlmap(target: str) -> dict:
    try:
        output_dir = f"/tmp/sqlmap_{abs(hash(target))}"
        result = subprocess.run(
            ["sqlmap", "-u", target, "--batch", "--level=2", "--risk=1",
             "--timeout=25", "--time-sec=5", "--threads=4",
             "--output-dir", output_dir, "--forms", "--crawl=2",
             "--random-agent", "--tamper=space2comment"],
            capture_output=True, text=True, timeout=300
        )
        output = result.stdout or ""
        vulnerabilities = []
        injectable_params = []

        for line in output.splitlines():
            line_lower = line.strip().lower()
            if "is vulnerable" in line_lower or "injectable" in line_lower:
                injectable_params.append(line.strip())
                vulnerabilities.append({
                    "name": "SQL Injection Found", "severity": "critical", "tool": "sqlmap",
                    "description": line.strip(), "cves": ["CWE-89"]
                })
            elif "might be injectable" in line_lower:
                injectable_params.append(line.strip())
                vulnerabilities.append({
                    "name": "Potential SQL Injection", "severity": "high", "tool": "sqlmap",
                    "description": line.strip(), "cves": ["CWE-89"]
                })

        # Parse payloads
        payloads = []
        for line in output.splitlines():
            if "payload:" in line.lower() or "type:" in line.lower():
                payloads.append(line.strip())

        return {
            "tool": "sqlmap", "target": target,
            "injectable_params": injectable_params,
            "payloads": payloads[:20],
            "vulnerabilities": vulnerabilities,
            "scan_completed": result.returncode == 0,
            "raw_output": _truncate_output(output)
        }
    except subprocess.TimeoutExpired:
        return {"tool": "sqlmap", "target": target, "injectable_params": [], "payloads": [],
                "vulnerabilities": [], "scan_completed": False, "error": "Scan timed out (300s)"}
    except Exception as e:
        logger.error(f"sqlmap failed: {e}")
        return {"tool": "sqlmap", "target": target, "injectable_params": [], "payloads": [],
                "vulnerabilities": [], "scan_completed": False, "error": str(e)}


# ── wpscan (WordPress scanner) ────────────────────────────────────────
def _run_wpscan(target: str) -> dict:
    try:
        json_file = f"/tmp/wpscan_{abs(hash(target))}.json"
        result = subprocess.run(
            ["wpscan", "--url", target, "--enumerate", "vp,vt,u,dbe",
             "--detection-mode", "aggressive", "-t", "20",
             "--request-timeout", "25", "--no-banner", "--no-update",
             "--format", "json", "-o", json_file],
            capture_output=True, text=True, timeout=300
        )

        data = {}
        try:
            with open(json_file, 'r') as f:
                data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            pass

        # Extract structured results
        wp_version = data.get("version", {})
        plugins = data.get("plugins", {})
        themes = data.get("themes", {})
        users = data.get("users", [])
        interesting = data.get("interesting_findings", [])

        vulnerabilities = []
        vuln_plugins = []
        vuln_themes = []

        # Plugin vulnerabilities
        for name, info in plugins.items():
            plugin_vulns = info.get("vulnerabilities", [])
            if plugin_vulns:
                vuln_plugins.append({"name": name, "version": info.get("version", {}).get("number", "unknown"),
                                     "vuln_count": len(plugin_vulns)})
            for v in plugin_vulns:
                cves = [ref.get("id", "") for ref in v.get("references", {}).get("cve", [])]
                vulnerabilities.append({
                    "name": f"Plugin: {name} — {v.get('title', 'Unknown')}", "severity": "high",
                    "tool": "wpscan", "description": v.get("title", ""),
                    "cves": [f"CVE-{c}" for c in cves] if cves else []
                })

        # Theme vulnerabilities
        for name, info in themes.items():
            theme_vulns = info.get("vulnerabilities", [])
            if theme_vulns:
                vuln_themes.append({"name": name, "version": info.get("version", {}).get("number", "unknown"),
                                     "vuln_count": len(theme_vulns)})
            for v in theme_vulns:
                cves = [ref.get("id", "") for ref in v.get("references", {}).get("cve", [])]
                vulnerabilities.append({
                    "name": f"Theme: {name} — {v.get('title', 'Unknown')}", "severity": "high",
                    "tool": "wpscan", "description": v.get("title", ""),
                    "cves": [f"CVE-{c}" for c in cves] if cves else []
                })

        # WP version vulns
        for v in wp_version.get("vulnerabilities", []):
            cves = [ref.get("id", "") for ref in v.get("references", {}).get("cve", [])]
            vulnerabilities.append({
                "name": f"WordPress Core — {v.get('title', 'Unknown')}", "severity": "critical",
                "tool": "wpscan", "description": v.get("title", ""),
                "cves": [f"CVE-{c}" for c in cves] if cves else []
            })

        return {
            "tool": "wpscan", "target": target,
            "is_wordpress": data.get("target_url") is not None,
            "wp_version": wp_version.get("number", "unknown") if wp_version else None,
            "plugins": {name: {"version": info.get("version", {}).get("number", "?"),
                               "outdated": info.get("outdated", False),
                               "vuln_count": len(info.get("vulnerabilities", []))}
                        for name, info in plugins.items()},
            "themes": {name: {"version": info.get("version", {}).get("number", "?"),
                              "vuln_count": len(info.get("vulnerabilities", []))}
                       for name, info in themes.items()},
            "users": [u.get("username", "") for u in users] if isinstance(users, list) else [],
            "interesting_findings": [f.get("to_s", f.get("url", "")) for f in interesting],
            "vulnerable_plugins": vuln_plugins,
            "vulnerable_themes": vuln_themes,
            "vulnerabilities": vulnerabilities,
            "scan_completed": True
        }
    except subprocess.TimeoutExpired:
        return {"tool": "wpscan", "target": target, "is_wordpress": False,
                "vulnerabilities": [], "scan_completed": False, "error": "Scan timed out (300s)"}
    except Exception as e:
        logger.error(f"wpscan failed: {e}")
        return {"tool": "wpscan", "target": target, "is_wordpress": False,
                "vulnerabilities": [], "scan_completed": False, "error": str(e)}


# ── gau (GetAllURLs — archive URL discovery) ─────────────────────────
def _run_gau(subdomain: str) -> dict:
    try:
        echo_proc = subprocess.Popen(["echo", subdomain], stdout=subprocess.PIPE, text=True)
        result = subprocess.run(
            ["gau", "--threads", "10", "--subs", "--blacklist", "png,jpg,gif,css,woff,woff2,svg,ico"],
            stdin=echo_proc.stdout, capture_output=True, text=True, timeout=120
        )
        echo_proc.stdout.close()

        urls = []
        interesting_urls = []
        param_urls = []
        js_files = []
        api_endpoints = []

        if result.returncode == 0 and result.stdout.strip():
            seen = set()
            for line in result.stdout.strip().splitlines():
                url = line.strip()
                if not url or url in seen:
                    continue
                seen.add(url)
                urls.append(url)

                url_lower = url.lower()
                if "?" in url and "=" in url:
                    param_urls.append(url)
                if url_lower.endswith(".js"):
                    js_files.append(url)
                if any(kw in url_lower for kw in ["/api/", "/v1/", "/v2/", "/graphql", "/rest/", "/json"]):
                    api_endpoints.append(url)
                if any(kw in url_lower for kw in ["admin", "login", "dashboard", "config", "backup",
                                                    "debug", "test", ".env", "phpinfo", "wp-admin",
                                                    "secret", "token", "password", ".sql", ".bak"]):
                    interesting_urls.append(url)

        vulnerabilities = []
        if interesting_urls:
            vulnerabilities.append({
                "name": "Sensitive URLs in Archives", "severity": "medium", "tool": "gau",
                "description": f"Found {len(interesting_urls)} potentially sensitive URLs in web archives",
                "cves": []
            })
        if param_urls:
            vulnerabilities.append({
                "name": "Parameterized URLs (potential injection points)", "severity": "info", "tool": "gau",
                "description": f"Found {len(param_urls)} URLs with parameters — potential attack surface",
                "cves": []
            })

        return {
            "tool": "gau", "subdomain": subdomain,
            "total_urls": len(urls),
            "urls": urls[:500],
            "interesting_urls": interesting_urls[:100],
            "param_urls": param_urls[:200],
            "js_files": js_files[:100],
            "api_endpoints": api_endpoints[:100],
            "vulnerabilities": vulnerabilities
        }
    except subprocess.TimeoutExpired:
        return {"tool": "gau", "subdomain": subdomain, "total_urls": 0, "urls": [],
                "interesting_urls": [], "param_urls": [], "js_files": [], "api_endpoints": [],
                "vulnerabilities": [], "error": "Timed out (120s)"}
    except Exception as e:
        logger.error(f"gau failed: {e}")
        return {"tool": "gau", "subdomain": subdomain, "total_urls": 0, "urls": [],
                "interesting_urls": [], "param_urls": [], "js_files": [], "api_endpoints": [],
                "vulnerabilities": [], "error": str(e)}


# ── waybackurls (Wayback Machine URL extraction) ─────────────────────
def _run_waybackurls(subdomain: str) -> dict:
    try:
        echo_proc = subprocess.Popen(["echo", subdomain], stdout=subprocess.PIPE, text=True)
        result = subprocess.run(
            ["waybackurls"],
            stdin=echo_proc.stdout, capture_output=True, text=True, timeout=120
        )
        echo_proc.stdout.close()

        urls = []
        interesting_urls = []
        param_urls = []
        extensions = {}

        if result.returncode == 0 and result.stdout.strip():
            seen = set()
            for line in result.stdout.strip().splitlines():
                url = line.strip()
                if not url or url in seen:
                    continue
                seen.add(url)
                urls.append(url)

                url_lower = url.lower()
                if "?" in url and "=" in url:
                    param_urls.append(url)

                # Track file extensions
                try:
                    path = url_lower.split("?")[0]
                    if "." in path.split("/")[-1]:
                        ext = path.split("/")[-1].rsplit(".", 1)[-1][:10]
                        extensions[ext] = extensions.get(ext, 0) + 1
                except (IndexError, ValueError):
                    pass

                if any(kw in url_lower for kw in ["admin", "login", "config", "backup", ".env",
                                                    "debug", "secret", "token", ".sql", ".bak",
                                                    "phpinfo", "wp-config", ".git", "passwd"]):
                    interesting_urls.append(url)

        vulnerabilities = []
        if interesting_urls:
            vulnerabilities.append({
                "name": "Sensitive URLs in Wayback Machine", "severity": "medium", "tool": "waybackurls",
                "description": f"Found {len(interesting_urls)} potentially sensitive archived URLs",
                "cves": []
            })

        return {
            "tool": "waybackurls", "subdomain": subdomain,
            "total_urls": len(urls),
            "urls": urls[:500],
            "interesting_urls": interesting_urls[:100],
            "param_urls": param_urls[:200],
            "extensions": dict(sorted(extensions.items(), key=lambda x: x[1], reverse=True)[:30]),
            "vulnerabilities": vulnerabilities
        }
    except subprocess.TimeoutExpired:
        return {"tool": "waybackurls", "subdomain": subdomain, "total_urls": 0, "urls": [],
                "interesting_urls": [], "param_urls": [], "extensions": {}, "vulnerabilities": [],
                "error": "Timed out (120s)"}
    except Exception as e:
        logger.error(f"waybackurls failed: {e}")
        return {"tool": "waybackurls", "subdomain": subdomain, "total_urls": 0, "urls": [],
                "interesting_urls": [], "param_urls": [], "extensions": {}, "vulnerabilities": [],
                "error": str(e)}


# ── Python SSL certificate fetch (fallback) ──────────────────────────
def _fetch_ssl_cert_python(hostname: str) -> dict:
    """Grab TLS certificate via Python's ssl module when httpx/tlsx fail."""
    try:
        ctx = ssl.create_default_context()
        with ctx.wrap_socket(socket.socket(socket.AF_INET, socket.SOCK_STREAM), server_hostname=hostname) as s:
            s.settimeout(10)
            s.connect((hostname, 443))
            cert = s.getpeercert()
            der_cert = s.getpeercert(binary_form=True)
            tls_version = s.version() or ""
            cipher_info = s.cipher() or ()

            subject = dict(x[0] for x in cert.get('subject', ()))
            issuer = dict(x[0] for x in cert.get('issuer', ()))

            # Compute fingerprint hashes from DER-encoded certificate
            fingerprint_hash = {}
            if der_cert:
                import hashlib
                fingerprint_hash = {
                    "md5": hashlib.md5(der_cert).hexdigest(),
                    "sha1": hashlib.sha1(der_cert).hexdigest(),
                    "sha256": hashlib.sha256(der_cert).hexdigest(),
                }

            return {
                "subject_cn": subject.get('commonName', ''),
                "issuer_cn": issuer.get('commonName', ''),
                "issuer_org": issuer.get('organizationName', ''),
                "not_before": cert.get('notBefore', ''),
                "not_after": cert.get('notAfter', ''),
                "subject_an": [san[1] for san in cert.get('subjectAltName', ())],
                "tls_version": tls_version,
                "cipher": cipher_info[0] if cipher_info else '',
                "fingerprint_hash": fingerprint_hash,
            }
    except Exception as e:
        logger.debug(f"Python SSL cert fetch failed for {hostname}: {e}")
        return {}


# ── fallback HTTP check ───────────────────────────────────────────────
def _fallback_http_check(target: str) -> dict:
    import urllib.request
    import urllib.error

    subdomain = target.replace('http://', '').replace('https://', '').split('/')[0]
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
                title = ""
                title_match = re.search(r'<title[^>]*>([^<]+)</title>', body, re.IGNORECASE)
                if title_match:
                    title = title_match.group(1).strip()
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
                    "tool": "httpx", "status_code": response.status, "content_length": len(body),
                    "title": title or subdomain, "webserver": server, "technologies": technologies,
                    "httpx_a": ip_addresses, "httpx_tech": technologies,
                    "tls": protocol == 'https', "httpx_tls_probe_status": protocol == 'https',
                    "url": test_url, "ip": ip_addresses[0] if ip_addresses else "", "location": location_data
                }
        except Exception:
            continue

    return {
        "tool": "httpx", "status_code": 0, "content_length": 0, "title": "Connection Failed",
        "webserver": "", "technologies": [], "httpx_a": ip_addresses or [], "httpx_tech": [],
        "tls": False, "httpx_tls_probe_status": False, "url": target,
        "ip": ip_addresses[0] if ip_addresses else "",
        "location": _get_ip_geolocation(ip_addresses[0]) if ip_addresses else {}
    }


# ── Generic output summarizer ────────────────────────────────────────
def _summarize_generic_output(tool: str, output: str) -> list:
    if not output or not output.strip():
        return []
    vulnerabilities = []
    lines = output.strip().split('\n')

    if tool == "gobuster":
        for line in lines:
            if "Status:" in line or "(Status:" in line:
                path_match = re.search(r'^(/[^\s]*)', line)
                status_match = re.search(r'Status:\s*(\d+)', line)
                if path_match and status_match:
                    path = path_match.group(1)
                    status = int(status_match.group(1))
                    if status in [200, 204, 301, 302, 307, 401, 403]:
                        severity = "medium" if status in [401, 403] else "low"
                        vulnerabilities.append({
                            "name": f"Directory Found ({status})", "severity": severity,
                            "tool": "gobuster", "description": f"Discovered path: {path} (HTTP {status})", "cves": []
                        })
    elif tool == "nikto":
        for line in lines:
            if "+ " in line and any(kw in line.lower() for kw in ["server", "vuln", "version", "disclosure", "header", "file", "directory"]):
                line_clean = line.strip("+ ").strip()
                if len(line_clean) > 10:
                    severity = "high" if any(r in line.lower() for r in ["vuln", "exploit", "injection"]) else "medium" if any(r in line.lower() for r in ["disclosure", "version"]) else "low"
                    cves = re.findall(r'CVE-\d{4}-\d{4,7}', line, re.IGNORECASE)
                    vulnerabilities.append({
                        "name": "Nikto Finding", "severity": severity, "tool": "nikto",
                        "description": line_clean[:200], "cves": [cve.upper() for cve in cves]
                    })
    elif tool == "testssl":
        for line in lines:
            if any(vuln in line.lower() for vuln in ["vulnerable", "weak", "insecure", "deprecated", "not ok", "medium", "high"]):
                if "NOT vulnerable" not in line and "not affected" not in line.lower():
                    severity = "high" if "vulnerable" in line.lower() else "medium" if "weak" in line.lower() else "low"
                    cves = re.findall(r'CVE-\d{4}-\d{4,7}', line, re.IGNORECASE)
                    vulnerabilities.append({
                        "name": "SSL/TLS Issue", "severity": severity, "tool": "testssl",
                        "description": line.strip()[:200], "cves": [cve.upper() for cve in cves]
                    })
    elif tool == "wpscan":
        for line in lines:
            if "Title:" in line or "[!]" in line:
                line_clean = line.strip("[!]").strip()
                if len(line_clean) > 10:
                    severity = "high" if any(r in line.lower() for r in ["sqli", "xss", "rce", "upload"]) else "medium"
                    cves = re.findall(r'CVE-\d{4}-\d{4,7}', line, re.IGNORECASE)
                    vulnerabilities.append({
                        "name": "WordPress Vulnerability", "severity": severity, "tool": "wpscan",
                        "description": line_clean[:200], "cves": [cve.upper() for cve in cves]
                    })
    elif tool == "sqlmap":
        for line in lines:
            if any(f in line.lower() for f in ["vulnerable", "injection", "sqlmap identified", "parameter", "payload"]):
                if "appears to be" in line.lower() or "identified" in line.lower():
                    vulnerabilities.append({
                        "name": "SQL Injection Point", "severity": "critical", "tool": "sqlmap",
                        "description": line.strip()[:200], "cves": []
                    })
    elif tool in ["waybackurls", "gau"]:
        url_count = len([l for l in lines if l.strip().startswith('http')])
        if url_count > 0:
            vulnerabilities.append({
                "name": "Historical URLs Discovered", "severity": "info", "tool": tool,
                "description": f"Found {url_count} historical URLs from web archives", "cves": []
            })

    if not vulnerabilities and len(output.strip()) > 20:
        vulnerabilities.append({
            "name": f"{tool.upper()} Findings", "severity": "info", "tool": tool,
            "description": "Tool produced output; review raw output for details."
        })

    return vulnerabilities


# ── Wordlist expansion helper ─────────────────────────────────────────
def _expand_with_wordlist_dnsx_httpx(domain, wordlist_path, limit, validate_httpx):
    try:
        if not os.path.exists(wordlist_path):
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

        dnsx_result = _run_dnsx(candidates)
        resolved_hosts = dnsx_result.get("resolved_hosts", [])

        if not resolved_hosts:
            resolved_ips = dnsx_result.get("resolved", [])
            if resolved_ips:
                for raw_line in dnsx_result.get("dnsx_all", []):
                    if isinstance(raw_line, str):
                        host_match = re.match(r'^([\w.-]+)', raw_line)
                        if host_match:
                            h = host_match.group(1).strip()
                            if h.endswith(domain):
                                resolved_hosts.append(h)
            if not resolved_hosts and dnsx_result.get("dnsx_host"):
                resolved_hosts = [dnsx_result["dnsx_host"]]

        if not validate_httpx:
            return resolved_hosts[:limit]

        alive = []
        for host in resolved_hosts[:limit]:
            target = _detect_target_url(host)
            httpx_result = _run_httpx(host, target)
            if httpx_result.get("status_code", 0) > 0:
                alive.append(host)
        return alive
    except Exception:
        return []


# ══════════════════════════════════════════════════════════════════════
# RISK SCORING & RESULT MERGING
# ══════════════════════════════════════════════════════════════════════

def _compute_risk_score(results: dict) -> dict:
    score, risks, fixes = 0, [], []
    vulns = results.get("vulnerabilities", [])
    ports = results.get("open_ports", []) or []
    techs = results.get("httpx_tech", []) or results.get("technologies", []) or []
    http_status = results.get("httpx_status_code", 0)
    tls_version = results.get("httpx_tls_version", "")
    has_tls = bool(results.get("httpx_tls_subject_cn") or results.get("httpx_tls_probe_status")
                    or results.get("httpx_tls_version") or results.get("httpx_tls_issuer_cn")
                    or (isinstance(results.get("ssl_certificate"), dict) and results["ssl_certificate"].get("subject_cn")))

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

    cves = results.get("cves", [])
    if cves:
        score += min(len(cves) * 10, 30)
        risks.append(f"{len(cves)} known CVEs: {', '.join(cves[:5])}")
        fixes.append("Apply patches for known CVEs immediately")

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

    if not has_tls and http_status > 0:
        score += 15
        risks.append("No TLS/SSL encryption — data in transit is exposed")
        fixes.append("Enable HTTPS with a valid TLS certificate")
    elif tls_version and tls_version in ("tls10", "tls11"):
        score += 10
        risks.append(f"Outdated TLS version: {tls_version}")
        fixes.append("Upgrade to TLS 1.2 or TLS 1.3")

    if http_status == 0:
        score = max(score, 5)

    dir_vulns = [v for v in vulns if isinstance(v, dict) and v.get("tool") in ("ffuf", "dirsearch")]
    if len(dir_vulns) > 20:
        score += 8
        risks.append(f"{len(dir_vulns)} accessible directories/paths found")
        fixes.append("Review exposed directories and restrict unauthorized access")

    score = min(score, 100)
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
        "risk_score": score, "risk_level": level, "summary": summary,
        "identified_risks": risks[:10], "recommended_fixes": fixes[:10],
    }


def _merge_scan_results(main_results: dict, tool_results: dict):
    """Merge tool results into main results for frontend cards."""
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
        # Populate technologies from httpx detection (store raw – frontend handles display dedup)
        httpx_techs = tool_results.get("technologies", []) or tool_results.get("httpx_tech", [])
        if httpx_techs:
            main_results["technologies"].extend(httpx_techs)

        # Store response headers from httpx
        if tool_results.get("response_headers"):
            main_results["response_headers"] = tool_results["response_headers"]

        status_code = tool_results.get("status_code", 0)
        if status_code > 0:
            inferred_ports = []
            if status_code in [200, 301, 302, 400, 401, 403, 404, 500]:
                inferred_ports.append({"port": 80, "protocol": "tcp", "state": "open", "service": "http", "version": "", "source": "httpx"})
            if tool_results.get("httpx_tls_probe_status") or tool_results.get("tls"):
                inferred_ports.append({"port": 443, "protocol": "tcp", "state": "open", "service": "https", "version": "", "source": "httpx"})
            existing_port_map = {p.get("port"): p for p in main_results.get("ports", []) if isinstance(p, dict)}
            for inferred_port in inferred_ports:
                pn = inferred_port["port"]
                if pn in existing_port_map:
                    # Upgrade service name if existing is unknown
                    if existing_port_map[pn].get("service") in ("", "unknown"):
                        existing_port_map[pn]["service"] = inferred_port["service"]
                else:
                    main_results["ports"].append(inferred_port)
                if pn not in main_results.get("open_ports", []):
                    main_results["open_ports"].append(pn)
            if main_results.get("open_ports"):
                main_results["open_ports"] = sorted(set(main_results["open_ports"]))

        if tool_results.get("httpx_a"):
            main_results["httpx_a"] = tool_results.get("httpx_a")
        elif tool_results.get("ip"):
            main_results["httpx_a"] = [tool_results.get("ip")]
        if tool_results.get("cname"):
            main_results["httpx_cname"] = tool_results.get("cname")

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
        elif tool_results.get("ip") or tool_results.get("httpx_a"):
            ip_to_lookup = tool_results.get("ip") or (tool_results.get("httpx_a", [])[0] if tool_results.get("httpx_a") else None)
            if ip_to_lookup:
                main_results["location"] = _get_ip_geolocation(ip_to_lookup)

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

        if main_results.get("httpx_tls_subject_cn") or main_results.get("httpx_tls_issuer_cn") or main_results.get("httpx_tls_not_after"):
            main_results["ssl_certificate"] = {
                "subject_cn": main_results.get("httpx_tls_subject_cn", ""),
                "issuer_cn": main_results.get("httpx_tls_issuer_cn", ""),
                "not_after": main_results.get("httpx_tls_not_after", ""),
                "not_before": main_results.get("httpx_tls_not_before", ""),
            }

        if tool_results.get("technologies"):
            main_results["technologies"].extend(tool_results["technologies"])

        # Fix httpx_tls_probe_status: set True if any actual TLS data exists
        if not main_results.get("httpx_tls_probe_status"):
            if (main_results.get("httpx_tls_version") or main_results.get("httpx_tls_subject_cn")
                    or main_results.get("httpx_tls_issuer_cn") or main_results.get("httpx_tls_not_after")
                    or (isinstance(main_results.get("ssl_certificate"), dict) and main_results["ssl_certificate"].get("subject_cn"))):
                main_results["httpx_tls_probe_status"] = True

    elif tool == "dnsx":
        if tool_results.get("dnsx_a"):
            main_results["dnsx_a"] = tool_results.get("dnsx_a")
            if not main_results.get("httpx_a"):
                main_results["httpx_a"] = tool_results.get("dnsx_a")
                if tool_results.get("dnsx_a") and len(tool_results["dnsx_a"]) > 0:
                    main_results["location"] = _get_ip_geolocation(tool_results["dnsx_a"][0])
        for key in ["dnsx_host", "dnsx_status_code", "dnsx_ttl", "dnsx_resolver", "dnsx_all", "dnsx_timestamp", "dnsx_raw_resp"]:
            if tool_results.get(key):
                main_results[key] = tool_results.get(key)

    elif tool == "nuclei":
        vulnerabilities = tool_results.get("vulnerabilities", [])
        main_results["vulnerabilities"].extend(vulnerabilities)
        main_results["nuclei_matches"] = vulnerabilities if isinstance(vulnerabilities, list) else []
        if tool_results.get("execution"):
            main_results["nuclei_execution"] = tool_results.get("execution")
        if tool_results.get("error"):
            main_results["nuclei_error"] = tool_results.get("error")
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
        # Deduplicate ports: prefer entries with known service name
        existing_ports = {p.get("port"): p for p in main_results.get("ports", []) if isinstance(p, dict)}
        for p in ports:
            if not isinstance(p, dict) or not p.get("port"):
                continue
            port_num = p["port"]
            if port_num in existing_ports:
                old_svc = existing_ports[port_num].get("service", "unknown")
                new_svc = p.get("service", "unknown")
                if old_svc in ("", "unknown") and new_svc not in ("", "unknown"):
                    existing_ports[port_num] = p
            else:
                existing_ports[port_num] = p
        main_results["ports"] = list(existing_ports.values())
        open_ports = sorted({p.get("port") for p in main_results["ports"] if isinstance(p, dict) and p.get("port")})
        if open_ports:
            main_results["open_ports"] = sorted(set(main_results.get("open_ports", []) + open_ports))
            main_results["nmap"] = {"open_ports": main_results["open_ports"]}
        if ports:
            has_port_finding = any(v.get("name") == "Open ports detected" for v in main_results["vulnerabilities"])
            if not has_port_finding:
                main_results["vulnerabilities"].append({
                    "name": "Open ports detected", "severity": "info", "tool": tool,
                    "description": f"Discovered {len(ports)} open ports."
                })
        if tool_results.get("ttl"):
            main_results["ttl"] = tool_results.get("ttl")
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
        if plugins:
            main_results["whatweb"] = {"plugins": plugins}

    elif tool == "tlsx":
        tls_data = tool_results.get("tls", {}) if isinstance(tool_results.get("tls"), dict) else {}
        if tls_data:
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
                    if not existing or existing in (False, 0, "", [], {}):
                        main_results[field] = val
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
            main_results["httpx_tls_probe_status"] = True
            if not main_results.get("ssl_certificate") and (main_results.get("httpx_tls_subject_cn") or main_results.get("httpx_tls_issuer_cn") or main_results.get("httpx_tls_not_after")):
                main_results["ssl_certificate"] = {
                    "subject_cn": main_results.get("httpx_tls_subject_cn", ""),
                    "issuer_cn": main_results.get("httpx_tls_issuer_cn", ""),
                    "not_after": main_results.get("httpx_tls_not_after", ""),
                    "not_before": main_results.get("httpx_tls_not_before", ""),
                }

    elif tool == "ffuf":
        ffuf_results = tool_results.get("results", [])
        main_results["ffuf"] = {"results": ffuf_results}
        main_results["ffuf_results"] = ffuf_results
        for item in ffuf_results[:50]:
            status = item.get("status", 0)
            url = item.get("url", "")
            if status in [301, 302, 307, 401, 403]:
                severity = "medium" if status in [401, 403] else "low"
                main_results["vulnerabilities"].append({
                    "name": f"Directory/Path Found ({status})", "severity": severity, "tool": "ffuf",
                    "description": f"Discovered directory: {url} (HTTP {status})", "matched_at": url, "cves": []
                })
            elif status in [200, 204]:
                main_results["vulnerabilities"].append({
                    "name": "Accessible Path Found", "severity": "info", "tool": "ffuf",
                    "description": f"Found accessible path: {url}", "matched_at": url, "cves": []
                })

    elif tool == "dirsearch":
        dirsearch_results = tool_results.get("results", [])
        main_results["dirsearch"] = {"results": dirsearch_results}
        for item in dirsearch_results[:50]:
            status = item.get("status", 0)
            url = item.get("url", "")
            if status in [301, 302, 307, 401, 403]:
                severity = "medium" if status in [401, 403] else "low"
                main_results["vulnerabilities"].append({
                    "name": f"Directory Found ({status})", "severity": severity, "tool": "dirsearch",
                    "description": f"Discovered directory: {url} (HTTP {status})", "matched_at": url, "cves": []
                })
            elif status in [200, 204]:
                main_results["vulnerabilities"].append({
                    "name": "Accessible Directory", "severity": "info", "tool": "dirsearch",
                    "description": f"Found accessible directory: {url}", "matched_at": url, "cves": []
                })

    elif tool == "subfinder":
        pass

    elif tool == "nikto":
        main_results["vulnerabilities"].extend(tool_results.get("vulnerabilities", []))
        tool_techs = tool_results.get("technologies", [])
        if tool_techs:
            main_results["technologies"].extend(tool_techs)
            main_results["httpx_tech"].extend(tool_techs)
        for vuln in tool_results.get("vulnerabilities", []):
            if isinstance(vuln, dict):
                for cve in vuln.get("cves", []):
                    if cve not in main_results.get("cves", []):
                        main_results.setdefault("cves", []).append(cve)

    elif tool == "testssl":
        main_results["vulnerabilities"].extend(tool_results.get("vulnerabilities", []))
        for vuln in tool_results.get("vulnerabilities", []):
            if isinstance(vuln, dict):
                for cve in vuln.get("cves", []):
                    if cve not in main_results.get("cves", []):
                        main_results.setdefault("cves", []).append(cve)

    elif tool == "wafw00f":
        tool_techs = tool_results.get("technologies", [])
        if tool_techs:
            main_results["technologies"].extend(tool_techs)
            main_results["httpx_tech"].extend(tool_techs)
        main_results["waf"] = tool_results.get("waf") or "None"

    elif tool == "curl":
        tool_techs = tool_results.get("technologies", [])
        if tool_techs:
            main_results["technologies"].extend(tool_techs)
            main_results["httpx_tech"].extend(tool_techs)
        if tool_results.get("headers"):
            main_results["response_headers"] = tool_results.get("headers")

    elif tool == "curl_body_tech":
        tool_techs = tool_results.get("technologies", [])
        if tool_techs:
            main_results["technologies"].extend(tool_techs)
            main_results["httpx_tech"].extend(tool_techs)

    elif tool == "gobuster":
        main_results["vulnerabilities"].extend(tool_results.get("vulnerabilities", []))
        if tool_results.get("results"):
            main_results["gobuster"] = {"results": tool_results.get("results")}

    elif tool == "dig":
        main_results["dig"] = {
            "records": tool_results.get("records", {}),
            "total_records": tool_results.get("total_records", 0),
            "record_types_found": tool_results.get("record_types_found", []),
            "vulnerabilities": tool_results.get("vulnerabilities", []),
        }
        main_results["vulnerabilities"].extend(tool_results.get("vulnerabilities", []))

    elif tool == "sqlmap":
        main_results["sqlmap"] = {
            "target": tool_results.get("target", ""),
            "injectable_params": tool_results.get("injectable_params", []),
            "payloads": tool_results.get("payloads", []),
            "scan_completed": tool_results.get("scan_completed", False),
            "error": tool_results.get("error"),
        }
        main_results["vulnerabilities"].extend(tool_results.get("vulnerabilities", []))

    elif tool == "wpscan":
        main_results["wpscan"] = {
            "target": tool_results.get("target", ""),
            "is_wordpress": tool_results.get("is_wordpress", False),
            "wp_version": tool_results.get("wp_version"),
            "plugins": tool_results.get("plugins", {}),
            "themes": tool_results.get("themes", {}),
            "users": tool_results.get("users", []),
            "interesting_findings": tool_results.get("interesting_findings", []),
            "scan_completed": tool_results.get("scan_completed", False),
            "error": tool_results.get("error"),
        }
        main_results["vulnerabilities"].extend(tool_results.get("vulnerabilities", []))

    elif tool == "gau":
        main_results["gau"] = {
            "total_urls": tool_results.get("total_urls", 0),
            "urls": tool_results.get("urls", []),
            "interesting_urls": tool_results.get("interesting_urls", []),
            "param_urls": tool_results.get("param_urls", []),
            "js_files": tool_results.get("js_files", []),
            "api_endpoints": tool_results.get("api_endpoints", []),
            "error": tool_results.get("error"),
        }
        main_results["vulnerabilities"].extend(tool_results.get("vulnerabilities", []))

    elif tool == "waybackurls":
        main_results["waybackurls"] = {
            "total_urls": tool_results.get("total_urls", 0),
            "urls": tool_results.get("urls", []),
            "interesting_urls": tool_results.get("interesting_urls", []),
            "param_urls": tool_results.get("param_urls", []),
            "extensions": tool_results.get("extensions", {}),
            "error": tool_results.get("error"),
        }
        main_results["vulnerabilities"].extend(tool_results.get("vulnerabilities", []))

    # amass removed — redundant with subfinder
    # elif tool == "amass":
    #     main_results["amass"] = {
    #         "subdomains": tool_results.get("subdomains", []),
    #         "total": tool_results.get("total", 0),
    #         "error": tool_results.get("error"),
    #     }

    # Merge generic findings
    findings = tool_results.get("findings", [])
    if findings:
        for f in findings:
            main_results["vulnerabilities"].append(f)

    raw_output = tool_results.get("raw_output") or tool_results.get("output")
    if raw_output:
        main_results["tool_outputs"][tool] = {"raw_output": raw_output}


# ──────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description='HexStrike AI Scanning Engine')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=8888, help='Port to bind to')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    args = parser.parse_args()
    logger.info(f"🚀 Starting HexStrike Scanning Engine on {args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == '__main__':
    main()
