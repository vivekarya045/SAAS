# ══════════════════════════════════════════════════════════════════════
# Ollama/Mistral AI risk analysis utilities — DISABLED
# Risk scoring is currently handled locally by _compute_risk_score()
# in the scanning engine. Uncomment when Ollama is needed again.
# ══════════════════════════════════════════════════════════════════════

# """Ollama/Mistral AI risk analysis utilities."""
#
# import json
# import logging
# from typing import Optional, Dict, Any, List
#
# import requests
#
# logger = logging.getLogger(__name__)
#
# OLLAMA_HOST = "http://ollama:11434"
# OLLAMA_MODEL = "mistral"
#
#
# def check_ollama_connection() -> bool:
#     try:
#         return requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5).status_code == 200
#     except Exception:
#         return False
#
#
# def ensure_model_pulled() -> bool:
#     try:
#         if not check_ollama_connection():
#             return False
#         resp = requests.post(f"{OLLAMA_HOST}/api/pull", json={"name": OLLAMA_MODEL}, timeout=1200)
#         return resp.status_code == 200
#     except requests.Timeout:
#         return True
#     except Exception:
#         return False
#
#
# def analyze_subdomain_risk(subdomain_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
#     """Analyze a single subdomain for security risks using Ollama."""
#     try:
#         ensure_model_pulled()
#         subdomain_name = subdomain_data.get("subdomain", "unknown")
#
#         prompt = (
#             "You are a security expert. Analyze the following subdomain data for security vulnerabilities.\n\n"
#             f"Subdomain: {subdomain_name}\n"
#             f"Open Ports: {subdomain_data.get('open_ports', [])}\n"
#             f"HTTP Status: {subdomain_data.get('httpx_status_code', 'N/A')}\n"
#             f"Technologies: {subdomain_data.get('httpx_tech', [])}\n"
#             f"DNS Records: {subdomain_data.get('dnsx_a', [])}\n\n"
#             'Respond with JSON only: {"identified_risks":[],"recommended_fixes":[],"risk_score":0,"summary":""}'
#         )
#
#         resp = requests.post(
#             f"{OLLAMA_HOST}/api/generate",
#             json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "temperature": 0.3},
#             timeout=180,
#         )
#
#         if resp.status_code == 200:
#             text = resp.json().get("response", "")
#             start = text.find("{")
#             end = text.rfind("}") + 1
#             if start != -1 and end > start:
#                 return json.loads(text[start:end])
#
#         return None
#     except Exception as e:
#         logger.error(f"Error analyzing subdomain: {e}")
#         return None
#
#
# def analyze_batch_subdomains(subdomains: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
#     """Analyze multiple subdomains, returning a dict keyed by subdomain name."""
#     if not subdomains or not check_ollama_connection():
#         return {}
#
#     results = {}
#     for idx, sub in enumerate(subdomains, 1):
#         name = sub.get("subdomain", f"unknown_{idx}")
#         analysis = analyze_subdomain_risk(sub)
#         results[name] = analysis or {
#             "identified_risks": ["Analysis failed"],
#             "recommended_fixes": ["Manual review needed"],
#             "risk_score": 0,
#             "summary": "Could not connect to Ollama",
#         }
#     return results
#
#
# def get_risk_color(score: int) -> str:
#     if score >= 80:
#         return "red"
#     if score >= 60:
#         return "orange"
#     if score >= 40:
#         return "yellow"
#     if score >= 20:
#         return "blue"
#     return "green"
