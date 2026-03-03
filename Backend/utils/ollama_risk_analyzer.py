import requests
import json
import logging
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)

OLLAMA_HOST = "http://ollama:11434"
OLLAMA_MODEL = "mistral"  # You can change to llama2, neural-chat, etc.

def check_ollama_connection():
    """Check if Ollama is available"""
    try:
        response = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
        return response.status_code == 200
    except Exception as e:
        logger.warning(f"Ollama not available: {e}")
        return False

def ensure_model_pulled():
    """Ensure the model is pulled before analysis"""
    try:
        # First check if Ollama is responding
        if not check_ollama_connection():
            logger.warning("Ollama is not responding")
            return False
        
        # Pull the model (this is async, so it may trigger download)
        # Increased to 1200s (20 minutes) for initial model download
        response = requests.post(
            f"{OLLAMA_HOST}/api/pull",
            json={"name": OLLAMA_MODEL},
            timeout=1200  # 20 minutes for model pull/download
        )
        if response.status_code == 200:
            logger.info(f"Model {OLLAMA_MODEL} pull request successful")
            return True
        else:
            logger.warning(f"Model pull returned status {response.status_code}")
            return False
    except requests.Timeout:
        logger.warning("Model pull timed out (model may still be downloading)")
        return True  # Return True as model might still be pulling
    except Exception as e:
        logger.error(f"Error pulling model: {e}")
        return False

def analyze_subdomain_risk(subdomain_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Analyze subdomain data for security risks using Ollama
    
    Args:
        subdomain_data: Dictionary containing subdomain information
        
    Returns:
        Dictionary with risk analysis or None if analysis fails
    """
    try:
        # Ensure model is pulled first
        if not ensure_model_pulled():
            logger.warning("Model not available, attempting anyway")
        
        subdomain_name = subdomain_data.get('subdomain', 'unknown')
        logger.info(f"Analyzing subdomain: {subdomain_name}")
        
        # Prepare the prompt for Ollama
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

        # Call Ollama API
        # IMPORTANT: Increased timeout to 180s (3 min) for Mistral model
        # First run can take 2+ minutes, subsequent runs 30-60s
        response = requests.post(
            f"{OLLAMA_HOST}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "temperature": 0.3  # Lower temperature for more consistent output
            },
            timeout=180  # 3 minutes for Ollama generate - Mistral can take time
        )

        if response.status_code == 200:
            result = response.json()
            response_text = result.get("response", "")
            
            # Try to extract JSON from response
            try:
                # Find JSON in response
                json_start = response_text.find("{")
                json_end = response_text.rfind("}") + 1
                
                if json_start != -1 and json_end > json_start:
                    json_str = response_text[json_start:json_end]
                    analysis = json.loads(json_str)
                    risk_score = analysis.get('risk_score', 0)
                    logger.info(f"✅ Risk analysis complete for {subdomain_name}: score={risk_score}/100")
                    return analysis
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON from Ollama response: {e}")
                # Return a default response if parsing fails
                return {
                    "identified_risks": ["Unable to analyze"],
                    "recommended_fixes": ["Please review manually"],
                    "risk_score": 50,
                    "summary": "Analysis incomplete"
                }
        else:
            logger.error(f"Ollama API error: {response.status_code}")
            return None
            
    except requests.ConnectionError:
        logger.error("Cannot connect to Ollama. Make sure the container is running.")
        return None
    except Exception as e:
        logger.error(f"Error analyzing subdomain: {e}")
        return None

def analyze_batch_subdomains(subdomains: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    Analyze multiple subdomains for security risks.
    Returns risk analysis for each subdomain mapped by subdomain name.
    
    Args:
        subdomains: List of subdomain data dictionaries
        
    Returns:
        Dictionary mapping subdomain names to their risk analysis
    """
    try:
        if not subdomains:
            logger.warning("No subdomains provided for batch analysis")
            return {}
        
        logger.info(f"Starting batch analysis for {len(subdomains)} subdomains")
        
        # Ensure model is ready
        if not check_ollama_connection():
            logger.error("Ollama is not available for batch analysis")
            return {}
        
        results = {}
        
        # Analyze each subdomain
        for idx, subdomain_data in enumerate(subdomains, 1):
            subdomain_name = subdomain_data.get('subdomain', f'unknown_{idx}')
            logger.info(f"🔍 Analyzing subdomain [{idx}/{len(subdomains)}]: {subdomain_name}")
            
            # Analyze this subdomain
            analysis = analyze_subdomain_risk(subdomain_data)
            
            if analysis:
                results[subdomain_name] = analysis
                risk_score = analysis.get('risk_score', 0)
                risk_level = 'CRITICAL' if risk_score >= 80 else 'HIGH' if risk_score >= 60 else 'MEDIUM' if risk_score >= 40 else 'LOW' if risk_score >= 20 else 'MINIMAL'
                logger.info(f"   ✓ [{idx}/{len(subdomains)}] {subdomain_name}: Risk Score {risk_score}/100 ({risk_level})")
            else:
                # Use fallback if analysis failed
                results[subdomain_name] = {
                    "identified_risks": ["Analysis failed"],
                    "recommended_fixes": ["Manual review needed"],
                    "risk_score": 0,
                    "summary": "Could not connect to Ollama"
                }
                logger.warning(f"   ✗ [{idx}/{len(subdomains)}] {subdomain_name}: Analysis failed")
        
        logger.info(f"Batch analysis completed. Analyzed {len(results)}/{len(subdomains)} subdomains")
        logger.info(f"✨ All subdomains risk analysis finished successfully!")
        return results
        
    except Exception as e:
        logger.error(f"Error in batch analysis: {e}")
        return {}

def get_risk_color(score: int) -> str:
    """Get color code based on risk score"""
    if score >= 80:
        return "red"  # Critical
    elif score >= 60:
        return "orange"  # High
    elif score >= 40:
        return "yellow"  # Medium
    elif score >= 20:
        return "blue"  # Low
    else:
        return "green"  # Minimal
