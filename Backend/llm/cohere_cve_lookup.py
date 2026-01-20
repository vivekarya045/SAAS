
import os
import json
import time
import re
import requests
import cohere
import os
from dotenv import load_dotenv

# Try loading .env from several likely locations so the project works
# whether run locally or inside the container. Order:
# 1) Backend/.env (local backend folder)
# 2) repo root .env (when docker-compose provides it)
# 3) default load_dotenv() (current working directory)
base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
dotenv_candidates = [
    os.path.join(base_dir, '.env'),
    os.path.join(base_dir, '..', '.env'),
    None,
]

for p in dotenv_candidates:
    try:
        if p:
            load_dotenv(dotenv_path=p)
        else:
            load_dotenv()
    except Exception:
        continue

# Get API key from environment
cohere_api_key = os.getenv("COHERE_API_KEY")

if not cohere_api_key:
    raise ValueError(
        "⚠️ Missing COHERE_API_KEY in environment — set COHERE_API_KEY in environment or Backend/.env"
    )


# Try to determine which version of Cohere client we have
try:
    # Try v2 client first
    client = cohere.ClientV2(api_key=cohere_api_key)
    COHERE_V2 = True
except:
    # Fall back to v1 client
    client = cohere.Client(cohere_api_key)
    COHERE_V2 = False

# === TERMINATION CONFIGURATION ===
MAX_SCAN_DEPTH = 3  # Maximum recursion depth
MAX_TOTAL_COMMANDS = 20  # Maximum total commands per subdomain
MIN_TIME_BETWEEN_COMMANDS = 2  # Minimum seconds between commands
MAX_SCAN_DURATION = 1800  # Maximum scan duration in seconds (30 minutes)
TERMINATION_KEYWORDS = [
    "no vulnerabilities found",
    "scan complete",
    "no interesting findings",
    "target unreachable",
    "connection refused",
    "timeout",
    "no response"
]

class ScanTerminator:
    """Class to manage scan termination conditions"""
    
    def __init__(self, max_depth=3, max_commands=20, max_duration=1800):
        self.max_depth = max_depth
        self.max_commands = max_commands
        self.max_duration = max_duration
        self.start_time = time.time()
        self.command_count = 0
        self.consecutive_failures = 0
        self.max_consecutive_failures = 3
        
    def should_terminate(self, current_depth, scan_data, last_output=""):
        """
        Determine if scanning should terminate based on multiple conditions
        """
        reasons = []
        
        # Check depth limit
        if current_depth >= self.max_depth:
            reasons.append(f"Maximum depth reached ({current_depth}/{self.max_depth})")
            
        # Check command count
        if self.command_count >= self.max_commands:
            reasons.append(f"Maximum commands executed ({self.command_count}/{self.max_commands})")
            
        # Check time limit
        elapsed_time = time.time() - self.start_time
        if elapsed_time >= self.max_duration:
            reasons.append(f"Maximum scan duration reached ({elapsed_time:.0f}s/{self.max_duration}s)")
            
        # Check for termination keywords in output
        if last_output and any(keyword in last_output.lower() for keyword in TERMINATION_KEYWORDS):
            reasons.append("Termination keywords found in output")
            
        # Check consecutive failures
        if self.consecutive_failures >= self.max_consecutive_failures:
            reasons.append(f"Too many consecutive failures ({self.consecutive_failures})")
            
        # Check if no new findings in recent scans
        executed_commands = scan_data.get("executed_commands", [])
        if len(executed_commands) >= 5:
            recent_outputs = [cmd.get("output", "") for cmd in executed_commands[-3:]]
            if all(len(output.strip()) < 50 for output in recent_outputs):
                reasons.append("No significant findings in recent scans")
        
        return reasons
    
    def increment_command_count(self):
        self.command_count += 1
        
    def record_failure(self):
        self.consecutive_failures += 1
        
    def record_success(self):
        self.consecutive_failures = 0
        
    def get_status(self):
        elapsed = time.time() - self.start_time
        return {
            "elapsed_time": elapsed,
            "commands_executed": self.command_count,
            "consecutive_failures": self.consecutive_failures,
            "time_remaining": max(0, self.max_duration - elapsed)
        }

# Initialize terminator (you should pass this as parameter to your scanning function)
terminator = ScanTerminator(MAX_SCAN_DEPTH, MAX_TOTAL_COMMANDS, MAX_SCAN_DURATION)

# === Fetch CVEs from NVD ===
def get_cve_info(tech_stack):
    if not tech_stack:
        return []

    base_url = "https://services.nvd.nist.gov/rest/json/cves/2.0"
    final_results = []
    total_limit = 10

    def clean_tech(tech):
        return tech.replace(":", " ").strip()

    for tech in tech_stack:
        cleaned_tech = clean_tech(tech)

        try:
            time.sleep(1.6)  # Respect NVD rate limit
            params = {
                "keywordSearch": cleaned_tech,
                "resultsPerPage": 3
            }

            response = requests.get(base_url, params=params)
            print("Fetched:", cleaned_tech)
            if response.status_code == 200:
                data = response.json()
                for vuln in data.get("vulnerabilities", []):
                    if len(final_results) >= total_limit:
                        break

                    cve_id = vuln["cve"]["id"]
                    desc = vuln["cve"]["descriptions"][0]["value"]

                    severity = "Unknown"
                    metrics = vuln["cve"].get("metrics", {})
                    if "cvssMetricV31" in metrics:
                        severity = metrics["cvssMetricV31"][0].get("cvssData", {}).get("baseSeverity", "Unknown")
                    elif "cvssMetricV2" in metrics:
                        severity = metrics["cvssMetricV2"][0].get("baseSeverity", "Unknown")

                    final_results.append({
                        "cve": cve_id,
                        "desc": desc,
                        "severity": severity
                    })
            else:
                print(f"⚠️ API error for {cleaned_tech}: {response.status_code}")
        except Exception as e:
            print(f"❌ Error fetching CVEs for {cleaned_tech}: {str(e)}")

        if len(final_results) >= total_limit:
            break

    return final_results

# === Helper function to call Cohere API ===
def call_cohere_chat(message_text, temperature=0.3, max_tokens=500):
    """Helper function to handle both v1 and v2 Cohere API calls"""
    try:
        if COHERE_V2:
            # V2 API uses messages format - try different models
            models_to_try = ["command-r-plus-08-2024", "command-r-08-2024", "command-r", "command"]
            
            for model in models_to_try:
                try:
                    response = client.chat(
                        model=model,
                        messages=[{"role": "user", "content": message_text}],
                        temperature=temperature,
                        max_tokens=max_tokens
                    )
                    print(f"✅ Successfully used model: {model}")
                    return response.message.content[0].text
                except Exception as model_error:
                    print(f"⚠️ Model {model} failed: {model_error}")
                    continue
            raise RuntimeError("All models failed in V2 API")
        else:
            # V1 API uses different parameters - try different models
            models_to_try = ["command-r-08-2024", "command-r", "command"]
            
            for model in models_to_try:
                try:
                    response = client.chat(
                        model=model,
                        message=message_text,
                        temperature=temperature,
                        max_tokens=max_tokens
                    )
                    print(f"✅ Successfully used model: {model}")
                    return response.text
                except Exception as model_error:
                    print(f"⚠️ Model {model} failed: {model_error}")
                    continue
            raise RuntimeError("All models failed in V1 API")
    except Exception as e:
        raise RuntimeError(f"Cohere API call failed: {e}")

# === Enhanced Risk Score + Recommendations with Tests ===
def get_risk_score_and_suggestions(subdomain_data):
    message = f"""
You are a cybersecurity expert evaluating a subdomain based on scan data. Analyze the provided JSON input and perform the following tasks:

1. Assign a **risk score from 0 to 10**:
   - 0-2 = Low risk (basic services, patched software)
   - 3-5 = Medium risk (some exposed services, minor vulnerabilities)  
   - 6-8 = High risk (critical services exposed, known vulnerabilities)
   - 9-10 = Critical risk (RCE vulnerabilities, admin panels, severe misconfigurations)

2. Provide a **clear justification**. Mention key risks such as:
   - Vulnerable technologies with CVE references
   - Open ports and exposed services
   - Security misconfigurations
   - Authentication weaknesses

3. Suggest **three actionable security recommendations**

4. Suggest **specific penetration tests** to validate the findings

Respond ONLY in valid JSON format:
{{
  "risk_score": <int>,
  "reason": "<detailed reason mentioning specific findings>",
  "suggestions": ["<actionable_tip1>", "<actionable_tip2>", "<actionable_tip3>"],
  "tests": ["<test_command1>", "<test_command2>", "<test_command3>"]
}}

Scan data:
{json.dumps(subdomain_data, indent=2)}
"""

    try:
        raw = call_cohere_chat(message, temperature=0.3, max_tokens=700)
        match = re.search(r"\{[\s\S]*\}", raw)
        if match:
            parsed = json.loads(match.group())
            # Ensure all required fields exist
            required_fields = ["risk_score", "reason", "suggestions", "tests"]
            for field in required_fields:
                if field not in parsed:
                    parsed[field] = [] if field in ["suggestions", "tests"] else "Unknown"
            return parsed
        else:
            raise ValueError("No valid JSON found.")
    except Exception as e:
        print("⚠️ Risk scoring error:", e)
        return {
            "risk_score": -1,
            "reason": f"Failed to get a response: {str(e)}",
            "suggestions": [],
            "tests": []
        }

# === Scan Comparison ===
def generate_scan_comparison_report(previous_scan, latest_scan, subdomain):
    message = f"""
Compare the following two scans for the subdomain '{subdomain}'. Highlight:
- Key differences in subdomains and vulnerabilities
- Improvements and new risks
- Suggestions to mitigate new risks

Previous Scan:
{json.dumps(previous_scan, indent=2)}

Latest Scan:
{json.dumps(latest_scan, indent=2)}
"""

    try:
        return call_cohere_chat(message, temperature=0.6, max_tokens=700)
    except Exception as e:
        raise RuntimeError(f"Cohere call failed: {e}")

# === Enhanced Get Next Commands with Termination Logic ===
def get_next_commands(scan_data, scan_terminator=None):
    """
    Enhanced function to get next commands based on scan context and previous outputs
    Now includes proper termination logic
    """
    
    # Extract context information
    subdomain = scan_data.get("subdomain", "target")
    url = scan_data.get("httpx_url", f"http://{subdomain}")
    current_depth = scan_data.get("current_depth", 0)
    last_output = scan_data.get("last_command_output", "")
    executed_commands = scan_data.get("executed_commands", [])
    
    # Check termination conditions if terminator is provided
    if scan_terminator:
        termination_reasons = scan_terminator.should_terminate(current_depth, scan_data, last_output)
        if termination_reasons:
            print(f"🛑 TERMINATING SCAN - Reasons: {'; '.join(termination_reasons)}")
            print(f"📊 Final Status: {scan_terminator.get_status()}")
            return {
                "commands": [],
                "explanation": f"Scan terminated: {'; '.join(termination_reasons)}",
                "terminated": True,
                "termination_reasons": termination_reasons,
                "final_status": scan_terminator.get_status(),
                "context_depth": current_depth
            }
    
    # Check for obvious termination conditions even without terminator
    if current_depth >= MAX_SCAN_DEPTH:
        print(f"🛑 Maximum depth {MAX_SCAN_DEPTH} reached")
        return {
            "commands": [],
            "explanation": f"Maximum scan depth ({MAX_SCAN_DEPTH}) reached",
            "terminated": True,
            "context_depth": current_depth
        }
    
    if len(executed_commands) >= MAX_TOTAL_COMMANDS:
        print(f"🛑 Maximum commands {MAX_TOTAL_COMMANDS} executed")
        return {
            "commands": [],
            "explanation": f"Maximum commands ({MAX_TOTAL_COMMANDS}) executed",
            "terminated": True,
            "context_depth": current_depth
        }
    
    # Build context-aware message
    context_info = ""
    if current_depth > 0:
        context_info = f"""
**CONTEXT:** This is depth {current_depth} of recursive scanning.

**PREVIOUS COMMAND OUTPUT:**
{last_output[:1000]}{'...(truncated)' if len(last_output) > 1000 else ''}

**ALREADY EXECUTED COMMANDS:**
{[cmd.get('command', 'Unknown') for cmd in executed_commands[-5:]]}

**INSTRUCTION:** Based on the above output, suggest follow-up commands to investigate deeper or exploit findings.
**IMPORTANT:** If the previous output shows no interesting findings or vulnerabilities, suggest fewer or no commands.
"""

    message = f"""
You are an expert in offensive security automation conducting recursive penetration testing.

{context_info}

**SCAN DATA:**
{json.dumps(scan_data, indent=2)}

**Your task:**
Suggest 3 specific CLI commands a penetration tester should run next, chosen **strictly from this toolset and avoid numbering the commands give exact command**:

**Available Tools (ONLY use these - others will FAIL):**
- nmap -sV -p <ports> <target> (port/service scanning)
- curl -I <url> (HTTP header analysis, redirects, SSL check)
- dig <domain> <record_type> (DNS enumeration - use ANY, A, MX, TXT, CNAME)
- whatweb <url> (web technology identification)
- sqlmap -u "<url>" --batch --risk=1 (SQL injection testing)
- wpscan --url <url> --enumerate vp,vt,u (WordPress security scan)

**FORBIDDEN Tools (will fail - DO NOT use):**
- nikto (TLS/SSL support broken)
- testssl.sh (hexdump dependency missing)
- dirb (not installed)
- fierce (not installed)
- gobuster (not installed)

**Fallback Strategy:**
- For directory scanning → use curl with common paths like /admin, /login, /api
- For SSL testing → use curl -I https://domain to verify certificate
- For subdomain discovery → use dig with different record types

**Rules:**
1. **CRITICAL:** Use ONLY tools from "Available Tools" list - forbidden tools will fail
2. Commands must be fully runnable without extra dependencies
3. For recursive scans (depth > 0): Focus on **exploiting or investigating** findings from previous outputs
4. For initial scans (depth 0): Focus on **discovery and enumeration**
5. Avoid repeating commands already executed
6. Make commands specific to the target (replace <url>, <domain>, <target> with actual values)
7. Prioritize high-value targets (admin panels, login pages, interesting directories)
8. **CRITICAL:** If previous output shows no vulnerabilities or interesting findings, suggest ZERO commands to terminate scanning
9. **DEPTH AWARENESS:** At depth {current_depth}/{MAX_SCAN_DEPTH}, be more selective about command suggestions
10. No numbering or apostrophe before command
11. **NEVER use: nikto, testssl.sh, dirb, fierce, gobuster** - they will fail
12. If scanning directories, use: curl -I https://target/admin or curl -I https://target/api
13. If checking SSL, use: curl -I https://target (not testssl.sh)

**Output format (plain text, no JSON, no markdown):**

<exact_command_1>
<exact_command_2>
<exact_command_3>

**Explanation:** State which finding triggered each command and why this is the logical next step. If no commands suggested, explain why scanning should terminate.

Target: {url}
Domain: {subdomain}
Current Depth: {current_depth}/{MAX_SCAN_DEPTH}
Commands Executed: {len(executed_commands)}/{MAX_TOTAL_COMMANDS}
"""

    try:
        raw = call_cohere_chat(message, temperature=0.2, max_tokens=800)
        lines = raw.strip().splitlines()
        commands = []
        explanation_lines = []

        # Parse commands and explanation
        explanation_started = False
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if this line starts explanation
            if any(keyword in line.lower() for keyword in ['explanation:', 'because', 'this command', 'the finding', 'based on', 'terminate', 'no commands']):
                explanation_started = True
            
            if not explanation_started:
                # This is a command line
                if line and not line.startswith('#') and not line.startswith('**') and not line.startswith('*'):
                    # Replace placeholders with actual values
                    processed_line = line.replace('<url>', url).replace('<target>', subdomain).replace('<domain>', subdomain)
                    commands.append(processed_line)
            else:
                explanation_lines.append(line)

        explanation = "\n".join(explanation_lines).strip()
        
        # Remove duplicates while preserving order
        unique_commands = []
        seen = set()
        for cmd in commands:
            if cmd not in seen:
                unique_commands.append(cmd)
                seen.add(cmd)
        
        # Filter out already executed commands
        executed_cmds = [cmd.get('command', '') for cmd in executed_commands]
        filtered_commands = [cmd for cmd in unique_commands if cmd not in executed_cmds]
        
        # Additional termination check based on output analysis
        should_terminate = False
        if not filtered_commands or len(filtered_commands) == 0:
            should_terminate = True
            
        # Check if explanation suggests termination
        if any(term in explanation.lower() for term in ['no commands', 'terminate', 'complete', 'finished', 'no further']):
            should_terminate = True
            
        print(f"🎯 Generated {len(filtered_commands)} new commands for depth {current_depth}")
        print("Commands:", filtered_commands[:3])  # Limit to 3 commands
        
        # Update terminator if provided
        if scan_terminator:
            scan_terminator.increment_command_count()
            if filtered_commands:
                scan_terminator.record_success()
            else:
                scan_terminator.record_failure()
        
        return {
            "commands": filtered_commands[:3] if not should_terminate else [],  # Limit to 3 commands max
            "explanation": explanation if explanation else "Commands suggested based on scan findings.",
            "context_depth": current_depth,
            "total_generated": len(unique_commands),
            "filtered_out": len(unique_commands) - len(filtered_commands),
            "terminated": should_terminate,
            "termination_reason": "No more commands to execute" if should_terminate else None
        }

    except Exception as e:
        print("⚠️ Error parsing commands and explanation:", e)
        if scan_terminator:
            scan_terminator.record_failure()
        return {
            "commands": [],
            "explanation": f"No commands available due to error: {str(e)}",
            "context_depth": current_depth,
            "total_generated": 0,
            "filtered_out": 0,
            "terminated": True,
            "termination_reason": f"Error: {str(e)}"
        }

# === Enhanced Command Output Analysis ===
def analyze_command_output(command, output, subdomain):
    """
    Analyze command output to identify vulnerabilities and suggest next steps
    Now includes termination recommendations
    """
    message = f"""
Analyze this penetration testing command output and identify:

1. **Vulnerabilities found** (with severity)
2. **Interesting findings** (exposed services, directories, etc.)
3. **False positives** to ignore
4. **Immediate next steps** for exploitation
5. **Should scanning continue?** (yes/no based on findings)

**Command:** {command}
**Target:** {subdomain}
**Output:**
{output[:2000]}{'...(truncated)' if len(output) > 2000 else ''}

Respond in JSON format:
{{
  "vulnerabilities": [
    {{"type": "vulnerability_name", "severity": "high/medium/low", "description": "details"}}
  ],
  "interesting_findings": ["finding1", "finding2"],
  "next_exploitation_steps": ["step1", "step2"],
  "confidence": "high/medium/low",
  "continue_scanning": true/false,
  "termination_reason": "reason if continue_scanning is false"
}}
"""

    try:
        raw = call_cohere_chat(message, temperature=0.3, max_tokens=600)
        match = re.search(r"\{[\s\S]*\}", raw)
        if match:
            result = json.loads(match.group())
            # Ensure required fields exist
            if "continue_scanning" not in result:
                result["continue_scanning"] = len(result.get("vulnerabilities", [])) > 0 or len(result.get("interesting_findings", [])) > 0
            return result
        else:
            return {
                "vulnerabilities": [], 
                "interesting_findings": [], 
                "next_exploitation_steps": [], 
                "confidence": "low",
                "continue_scanning": False,
                "termination_reason": "Failed to parse output"
            }
    except Exception as e:
        print(f"⚠️ Output analysis error: {e}")
        return {
            "vulnerabilities": [], 
            "interesting_findings": [], 
            "next_exploitation_steps": [], 
            "confidence": "low",
            "continue_scanning": False,
            "termination_reason": f"Analysis error: {str(e)}"
        }

# === Example usage with termination ===
def run_recursive_scan_with_termination(subdomain, initial_scan_data):
    """
    Example function showing how to implement recursive scanning with proper termination
    """
    print(f"🚀 Starting recursive scan for {subdomain}")
    
    # Initialize terminator
    scan_terminator = ScanTerminator(MAX_SCAN_DEPTH, MAX_TOTAL_COMMANDS, MAX_SCAN_DURATION)
    
    scan_data = initial_scan_data.copy()
    scan_data["subdomain"] = subdomain
    scan_data["current_depth"] = 0
    scan_data["executed_commands"] = []
    
    while True:
        # Get next commands
        result = get_next_commands(scan_data, scan_terminator)
        
        # Check if terminated
        if result.get("terminated", False):
            print(f"✅ Scan completed: {result.get('explanation')}")
            break
            
        commands = result.get("commands", [])
        if not commands:
            print("✅ No more commands to execute")
            break
            
        # Execute commands (you would implement actual command execution here)
        for cmd in commands:
            print(f"🔍 Executing: {cmd}")
            # Simulate command execution
            time.sleep(MIN_TIME_BETWEEN_COMMANDS)
            
            # Add to executed commands
            scan_data["executed_commands"].append({
                "command": cmd,
                "output": "simulated output",  # Replace with actual output
                "timestamp": time.time()
            })
            
            # Check termination after each command
            if scan_terminator.should_terminate(scan_data["current_depth"], scan_data):
                print("🛑 Terminating due to limits")
                return scan_data
        
        # Increment depth for next iteration
        scan_data["current_depth"] += 1
    
    return scan_data

