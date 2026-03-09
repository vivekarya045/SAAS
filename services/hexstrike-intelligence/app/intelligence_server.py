#!/usr/bin/env python3
"""
HexStrike Intelligence Server - AI-Powered Risk Analysis
Standalone microservice for Ollama-based vulnerability analysis and risk scoring.
"""

import os
import json
import logging
import re
from datetime import datetime

import requests
from flask import Flask, request, jsonify

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://ollama:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "mistral")


# ──────────────────────────────────────────────────────────────────────
# Ollama connectivity
# ──────────────────────────────────────────────────────────────────────
def _check_ollama_connection() -> bool:
    try:
        r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
        return r.status_code == 200
    except Exception:
        return False


def _ensure_model_pulled() -> bool:
    try:
        if not _check_ollama_connection():
            return False
        r = requests.post(
            f"{OLLAMA_HOST}/api/pull",
            json={"name": OLLAMA_MODEL},
            timeout=1200
        )
        if r.status_code == 200:
            logger.info(f"Model {OLLAMA_MODEL} pull request successful")
            return True
        return False
    except requests.Timeout:
        return True
    except Exception as e:
        logger.error(f"Error pulling model: {e}")
        return False


# ──────────────────────────────────────────────────────────────────────
# Risk analysis
# ──────────────────────────────────────────────────────────────────────
def _analyze_subdomain_risk(subdomain_data: dict) -> dict | None:
    try:
        _ensure_model_pulled()
        subdomain_name = subdomain_data.get('subdomain', 'unknown')
        logger.info(f"Analyzing subdomain: {subdomain_name}")

        prompt = f"""You are a security expert. Analyze the following subdomain data for security vulnerabilities and risks.

Subdomain: {subdomain_name}

Key Data:
- Open Ports: {subdomain_data.get('open_ports', [])}
- HTTP Status: {subdomain_data.get('httpx_status_code', 'N/A')}
- SSL Valid: {subdomain_data.get('ssl_certificate', {}).get('not_after', 'Unknown')}
- Technologies: {subdomain_data.get('httpx_tech', [])}
- DNS Records: {subdomain_data.get('dnsx_a', [])}

Provide a JSON response with EXACTLY this structure (no markdown, no extra text):
{{
    "identified_risks": ["risk1", "risk2", "risk3"],
    "recommended_fixes": ["fix1", "fix2", "fix3"],
    "risk_score": 65,
    "summary": "Brief security assessment"
}}

Risk scoring: 0-20 (minimal), 20-40 (low), 40-60 (medium), 60-80 (high), 80-100 (critical)"""

        r = requests.post(
            f"{OLLAMA_HOST}/api/generate",
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "temperature": 0.3},
            timeout=180
        )
        if r.status_code == 200:
            response_text = r.json().get("response", "")
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start != -1 and json_end > json_start:
                analysis = json.loads(response_text[json_start:json_end])
                logger.info(f"Risk analysis complete for {subdomain_name}: score={analysis.get('risk_score', 0)}/100")
                return analysis
        return None
    except Exception as e:
        logger.error(f"Error analyzing subdomain: {e}")
        return None


def _compute_local_risk(results: dict) -> dict:
    """Local risk scoring without Ollama dependency."""
    score, risks, fixes = 0, [], []
    vulns = results.get("vulnerabilities", [])
    ports = results.get("open_ports", []) or []
    techs = results.get("httpx_tech", []) or results.get("technologies", []) or []
    has_tls = bool(results.get("httpx_tls_subject_cn") or results.get("httpx_tls_probe_status"))
    tls_version = results.get("httpx_tls_version", "")
    http_status = results.get("httpx_status_code", 0)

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

    return {
        "risk_score": score, "risk_level": level,
        "summary": f"Risk level: {level} ({score}/100). {len(vulns)} vulnerabilities, {len(ports)} open ports.",
        "identified_risks": risks[:10], "recommended_fixes": fixes[:10],
    }


# ══════════════════════════════════════════════════════════════════════
# FLASK ENDPOINTS
# ══════════════════════════════════════════════════════════════════════

@app.route('/health', methods=['GET'])
def health_check():
    ollama_up = _check_ollama_connection()
    return jsonify({
        "status": "healthy",
        "server": "hexstrike-intelligence",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "ollama_connected": ollama_up,
        "ollama_model": OLLAMA_MODEL
    })


@app.route('/api/ollama/status', methods=['GET'])
def ollama_status():
    connected = _check_ollama_connection()
    models = []
    if connected:
        try:
            r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
            if r.status_code == 200:
                models = [m.get("name") for m in r.json().get("models", [])]
        except Exception:
            pass
    return jsonify({
        "connected": connected,
        "host": OLLAMA_HOST,
        "model": OLLAMA_MODEL,
        "available_models": models
    })


@app.route('/api/analyze-risk', methods=['POST'])
def analyze_risk():
    """Analyze a single subdomain's risk using Ollama AI."""
    data = request.get_json()
    subdomain_data = data.get('subdomain_data', data)
    use_ai = data.get('use_ai', True)

    if use_ai and _check_ollama_connection():
        result = _analyze_subdomain_risk(subdomain_data)
        if result:
            return jsonify({"status": "success", "analysis": result, "engine": "ollama"})

    result = _compute_local_risk(subdomain_data)
    return jsonify({"status": "success", "analysis": result, "engine": "local"})


@app.route('/api/analyze-risk/batch', methods=['POST'])
def analyze_risk_batch():
    """Batch analyze multiple subdomains."""
    data = request.get_json()
    subdomains = data.get('subdomains', [])
    use_ai = data.get('use_ai', True)
    ollama_available = use_ai and _check_ollama_connection()

    results = {}
    for idx, sub_data in enumerate(subdomains, 1):
        name = sub_data.get('subdomain', f'unknown_{idx}')
        logger.info(f"Analyzing [{idx}/{len(subdomains)}]: {name}")

        analysis = None
        if ollama_available:
            analysis = _analyze_subdomain_risk(sub_data)

        if not analysis:
            analysis = _compute_local_risk(sub_data)

        results[name] = analysis

    return jsonify({
        "status": "success",
        "total_analyzed": len(results),
        "results": results,
        "engine": "ollama" if ollama_available else "local"
    })


@app.route('/api/trigger-risk-analysis', methods=['POST'])
def trigger_risk_analysis():
    """Accept scan_id and subdomain results from the processing layer, run analysis."""
    data = request.get_json()
    scan_id = data.get('scan_id')
    subdomain_results = data.get('subdomain_results', [])

    if not subdomain_results:
        return jsonify({"status": "error", "message": "No subdomain results provided"}), 400

    ollama_available = _check_ollama_connection()
    analyzed = {}
    for sub_data in subdomain_results:
        name = sub_data.get('subdomain', 'unknown')
        if ollama_available:
            result = _analyze_subdomain_risk(sub_data)
        else:
            result = _compute_local_risk(sub_data)
        if result:
            analyzed[name] = result

    return jsonify({
        "status": "success", "scan_id": scan_id,
        "total_analyzed": len(analyzed), "results": analyzed,
        "engine": "ollama" if ollama_available else "local"
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8889, debug=True)
