import subprocess
from .automated_tools.testssl_runner import run_testssl_scan# 👈 import your testssl function
from .automated_tools.nmap_automate import run_nmap_custom
from .automated_tools.wpscan import run_wpscan_custom
from .automated_tools.nikto import run_nikto_scan
from .automated_tools.curl import run_curl_scan
from .automated_tools.dig import run_dig_custom
from .automated_tools.whatweb import run_whatweb_scan
from .automated_tools.sqlmap import run_sqlmap_scan

# List of actually available tools (exclude broken ones)
AVAILABLE_TOOLS = [
    'nmap',      # Works ✓
    'curl',      # Works ✓ 
    'dig',       # Works ✓
    'whatweb',   # Works ✓
    'sqlmap',    # Works ✓
    'wpscan'     # Works ✓
    # NOTE: nikto (SSL issues), testssl.sh (hexdump missing), dirb, fierce not available
]

def get_available_tools_list():
    """Return list of working tools for LLM prompts"""
    return AVAILABLE_TOOLS

# --------------------
# TOOL-SPECIFIC FUNCTIONS
# --------------------
def run_nmap(command):
    print("🔍 Running Nmap scan...")
    result = run_nmap_custom(command)
    print(result)
    return result

def run_curl(command):
    print("Running Curl:")
    result = run_curl_scan(command)
    print(result)
    return result

def run_dig(command):
    print("Running dig:")
    result = run_dig_custom(command)
    print(result)
    return result

def run_wpscan(command):
    result = run_wpscan_custom(command)
    print(result)
    return result

def run_nikto(command):
    print("🧪 Running Nikto...")
    import re
    # Extract the URL after -h
    match = re.search(r"-h\s+(\S+)", command)
    if match:
        target_url = match.group(1)
        result = run_nikto_scan(target_url)
        return result
    else:
        msg = "❌ Could not extract URL from Nikto command."
        print(msg)
        return msg


def run_testssl(command):
    print("🔐 Running testssl.sh...")
    domain = command.strip().split()[-1]  # Extract domain
    result = run_testssl_scan(domain)  # Call imported custom function
    return result

def run_whatweb(command):
    print("🔍 Running WhatWeb...")
    # Extract URL from command (last argument typically)
    import re
    match = re.search(r'(https?://\S+|\S+\.\S+)', command)
    if match:
        target_url = match.group(1)
        # Add https:// if not present
        if not target_url.startswith(('http://', 'https://')):
            target_url = f'https://{target_url}'
        return run_whatweb_scan(target_url)
    else:
        msg = "❌ Could not extract URL from WhatWeb command."
        print(msg)
        return msg

def run_sqlmap(command):
    print("💉 Running SQLMap...")
    return run_sqlmap_scan(command)

# --------------------
# TOOL EXECUTOR
# --------------------
def run_nuclei(command):
    """
    Run Nuclei vulnerability scanner
    Example: nuclei -u https://target.com -t cves/ -severity high
    """
    try:
        # Extract arguments from command
        parts = command.split()
        if len(parts) < 2:
            return "❌ Nuclei Error: No target URL provided. Usage: nuclei -u <url> [-t templates] [-severity level]"
        
        # Build nuclei command
        nuclei_cmd = ['nuclei'] + parts[1:]  # Skip 'nuclei' from command
        
        result = subprocess.run(
            nuclei_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=120  # 2 minute timeout
        )
        
        output = result.stdout or result.stderr
        if not output or output.strip() == '':
            return "✅ Nuclei scan completed - No vulnerabilities found"
        
        return output
    except subprocess.TimeoutExpired:
        return "⏱️ Nuclei Error: Scan timed out (>2 minutes)"
    except FileNotFoundError:
        return "❌ Nuclei Error: nuclei command not found. Install: apt-get install nuclei or go install -v github.com/projectdiscovery/nuclei/v2/cmd/nuclei@latest"
    except Exception as e:
        return f"❌ Nuclei Error: {str(e)}"

def run_zap(command):
    """
    Run OWASP ZAP scan using Python API
    Example: zap-scan http://target.com
    """
    try:
        from zapv2 import ZAPv2
        import re
        
        # Extract target URL from command
        parts = command.split()
        if len(parts) < 2:
            return "❌ ZAP Error: No target URL provided. Usage: zap-scan <url>"
        
        target_url = parts[1]
        
        # Validate URL
        if not (target_url.startswith('http://') or target_url.startswith('https://')):
            target_url = f"https://{target_url}"
        
        # ZAP configuration
        ZAP_ADDRESS = '127.0.0.1'
        ZAP_PORT = '8080'
        ZAP_API_KEY = 'dvigc843ovpnr2ff4t7444vsku'
        
        # Try to connect to ZAP
        try:
            zap = ZAPv2(
                apikey=ZAP_API_KEY,
                proxies={
                    'http': f'http://{ZAP_ADDRESS}:{ZAP_PORT}',
                    'https': f'http://{ZAP_ADDRESS}:{ZAP_PORT}'
                }
            )
            zap_version = zap.core.version
        except Exception as conn_err:
            # If ZAP daemon not running, return helpful message
            return f"⚠️ ZAP Error: ZAP proxy not running on {ZAP_ADDRESS}:{ZAP_PORT}. Start ZAP daemon first: zap.sh -daemon -config api.disablekey=true -port {ZAP_PORT}"
        
        # Quick spider scan
        spider_id = zap.spider.scan(target_url)
        import time
        time.sleep(2)
        
        # Wait for spider (max 30 seconds)
        for _ in range(15):
            status = int(zap.spider.status(spider_id))
            if status >= 100:
                break
            time.sleep(2)
        
        # Get alerts
        alerts = zap.core.alerts(baseurl=target_url)
        
        # Format output
        output = f"🕷️ ZAP Spider Scan Results for {target_url}\n"
        output += f"ZAP Version: {zap_version}\n"
        output += f"Alerts Found: {len(alerts)}\n\n"
        
        if alerts:
            for alert in alerts[:10]:  # Limit to 10 alerts
                output += f"\n[{alert.get('risk', 'Unknown')}] {alert.get('alert', 'No name')}\n"
                output += f"  URL: {alert.get('url', 'N/A')}\n"
                output += f"  Description: {alert.get('description', 'N/A')[:100]}...\n"
        else:
            output += "✅ No security alerts found\n"
        
        return output
        
    except ImportError:
        return "❌ ZAP Error: python-owasp-zap-v2.4 package not installed. Run: pip install python-owasp-zap-v2.4"
    except Exception as e:
        return f"❌ ZAP Error: {str(e)}"

def run_command(command):
    """
    Execute a security tool command and return its output.
    Returns string output from the command execution.
    """
    tool = command.strip().split()[0]

    if tool == "nmap":
        return run_nmap(command)
    elif tool == "curl":
        return run_curl(command)
    elif tool == "wpscan":
        return run_wpscan(command)
    elif tool == "nikto":
        return run_nikto(command)
    elif tool == "testssl.sh":
        return run_testssl(command)
    elif tool == "dig":
        return run_dig(command)
    elif tool == "whatweb":
        return run_whatweb(command)
    elif tool == "sqlmap":
        return run_sqlmap(command)
    elif tool == "zap-scan":
        return run_zap(command)
    elif tool == "nuclei":
        return run_nuclei(command)
    else:
        msg = f"❌ Unknown tool: {tool}"
        print(msg)
        return msg


