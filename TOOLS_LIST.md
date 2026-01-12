# 🛠️ Complete List of Security Tools Implemented

## Overview
This document lists all security tools integrated into the Vulnerability Scanner platform, along with their exact commands, arguments, and usage.

---

## 1. 🌐 Subdomain Enumeration Tools

### 1.1 Subfinder
**Purpose:** Passive subdomain discovery using multiple data sources

**Binary Location:** `Backend/tools/subfinder.exe`

**Command:**
```bash
subfinder -d <domain> -silent
```

**Arguments:**
- `-d <domain>` - Target domain for subdomain discovery
- `-silent` - Silent mode (only outputs subdomains)

**Output:** List of discovered subdomains (one per line)

**Usage in Code:** `Backend/utils/subfinder_enrich.py`

---

### 1.2 Knockpy
**Purpose:** DNS-based subdomain enumeration with certificate analysis

**Installation:** `pip install knockpy`

**Command:**
```bash
knockpy <domain>
```

**Arguments:**
- `<domain>` - Target domain to scan
- Automatically performs DNS lookups and certificate transparency checks

**Output:** JSON with subdomains, IPs, certificates

**Usage in Code:** `Backend/utils/knockpy_runner.py`

---

## 2. 🔍 DNS & Network Reconnaissance Tools

### 2.1 DNSx
**Purpose:** DNS enumeration and record collection

**Binary Location:** `Backend/tools/dnsx.exe`

**Command:**
```bash
dnsx -silent -json
```

**Arguments:**
- `-silent` - Suppress banner and progress
- `-json` - JSON output format
- Reads domains from stdin

**Output:** JSON with DNS records (A, AAAA, CNAME, MX, etc.)

**Usage in Code:** `Backend/utils/subfinder_enrich.py`

**Example Output:**
```json
{
  "host": "example.com",
  "a": ["93.184.216.34"],
  "aaaa": ["2606:2800:220:1:248:1893:25c8:1946"]
}
```

---

### 2.2 Dig
**Purpose:** DNS lookup and diagnostics

**Command:**
```bash
wsl -d Ubuntu-22.04 dig <domain> <record_type>
```

**Common Arguments:**
- `dig <domain>` - Basic A record lookup
- `dig <domain> MX` - Mail server records
- `dig <domain> NS` - Name server records
- `dig <domain> TXT` - TXT records
- `dig <domain> ANY` - All records
- `+short` - Short output format
- `+trace` - Trace delegation path

**Usage in Code:** `Backend/utils/automated_tools/dig.py`

---

### 2.3 Nmap
**Purpose:** Port scanning and service detection

**Command (Basic):**
```bash
wsl -d Ubuntu-22.04 -- nmap --unprivileged -Pn <target>
```

**Arguments:**
- `--unprivileged` - Run without root privileges
- `-Pn` - Skip host discovery (treat as online)
- `-p-` - Scan all 65535 ports
- `-sV` - Version detection
- `-sC` - Run default scripts
- `-A` - Aggressive scan (OS, version, scripts, traceroute)
- `-T4` - Timing template (faster)
- `-oN <file>` - Normal output to file

**Custom Nmap Commands (via API):**
```bash
nmap -sV -p 80,443,8080 <target>
nmap -A -T4 <target>
nmap -p- --min-rate=1000 <target>
nmap --script vuln <target>
nmap -sU -p 53,161,162 <target>  # UDP scan
```

**Usage in Code:**
- `Backend/nmap.py` - Basic scanning
- `Backend/utils/automated_tools/nmap_automate.py` - Custom commands

---

## 3. 🌍 HTTP/Web Analysis Tools

### 3.1 HTTPx
**Purpose:** HTTP probing, header analysis, and technology detection

**Binary Location:** `Backend/tools/httpx.exe`

**Command:**
```bash
httpx -silent -json -tls-probe
```

**Arguments:**
- `-silent` - Suppress banner
- `-json` - JSON output
- `-tls-probe` - Probe for TLS/SSL details
- `-status-code` - Show status codes
- `-title` - Extract page titles
- `-tech-detect` - Detect technologies
- `-follow-redirects` - Follow redirects
- `-content-length` - Show content length

**Output:** JSON with HTTP response details

**Usage in Code:** `Backend/utils/subfinder_enrich.py`

**Example Output:**
```json
{
  "url": "https://example.com",
  "status_code": 200,
  "content_length": 1256,
  "title": "Example Domain",
  "webserver": "nginx",
  "tls": {
    "version": "TLSv1.3",
    "cipher": "TLS_AES_256_GCM_SHA384"
  }
}
```

---

### 3.2 WhatWeb
**Purpose:** Web technology fingerprinting and CMS detection

**Command:**
```bash
whatweb --log-json=- <url>
```

**Arguments:**
- `--log-json=-` - Output JSON to stdout
- `--aggression=<1-4>` - Aggression level (default: 1)
- `--user-agent=<string>` - Custom user agent
- `--follow-redirect=always` - Follow redirects

**Output:** JSON with detected technologies, versions, and plugins

**Usage in Code:** `Backend/utils/whatweb.py`

**Example Output:**
```json
{
  "target": "https://example.com",
  "http_status": 200,
  "plugins": {
    "HTTPServer": ["nginx/1.18.0"],
    "Title": ["Example Domain"],
    "Script": ["text/javascript"]
  }
}
```

---

### 3.3 cURL
**Purpose:** Custom HTTP requests and header inspection

**Command:**
```bash
wsl -d Ubuntu-22.04 bash -c "curl [options] <url>"
```

**Common Arguments:**
- `-I` - Fetch headers only
- `-v` - Verbose output
- `-L` - Follow redirects
- `-A "<agent>"` - Set user agent
- `-H "Header: Value"` - Custom header
- `-X POST` - HTTP method
- `-d "data"` - POST data
- `-k` - Ignore SSL errors
- `--connect-timeout <sec>` - Connection timeout
- `-o <file>` - Save output to file

**Usage in Code:** `Backend/utils/automated_tools/curl.py`

**Examples:**
```bash
curl -I https://example.com
curl -v -H "X-Custom: Value" https://example.com
curl -X POST -d "user=admin" https://example.com/login
```

---

## 4. 🛡️ Vulnerability Scanning Tools

### 4.1 OWASP ZAP
**Purpose:** Web application vulnerability scanner

**API Connection:**
```python
zap = ZAPv2(
    apikey='your_api_key',
    proxies={
        'http': 'http://localhost:8080',
        'https': 'http://localhost:8080'
    }
)
```

**Spider Scan:**
```python
zap.spider.set_option_max_children(1)
zap.spider.set_option_max_depth(1)
spider_id = zap.spider.scan(target_url)
```

**Active Scan:**
```python
zap.ascan.set_option_thread_per_host(20)
zap.ascan.enable_scanners("40012,40018")  # XSS + SQLi
ascan_id = zap.ascan.scan(target_url)
```

**Passive Scan:**
```python
alerts = zap.core.alerts(baseurl=target_url)
```

**Scan Policies:**
- Spider: Crawls website structure
- Active: Tests for vulnerabilities (XSS, SQLi, CSRF, etc.)
- Passive: Analyzes traffic for issues

**Usage in Code:**
- `Backend/zap.py` - Direct scanning
- `Backend/utils/zap.py` - Integration with pipeline
- `Backend/utils/knockpy_runner.py` - Knockpy integration
- `Backend/utils/subfinder_runner.py` - Subfinder integration

**Vulnerability Categories Detected:**
- Cross-Site Scripting (XSS)
- SQL Injection
- Command Injection
- Path Traversal
- CSRF
- Security Headers
- Cookie Security
- SSL/TLS Issues

---

### 4.2 Nikto
**Purpose:** Web server vulnerability scanner

**Command:**
```bash
wsl -d Ubuntu-22.04 /usr/bin/nikto -h <target_url>
```

**Arguments:**
- `-h <host>` - Target host/URL
- `-p <port>` - Target port
- `-ssl` - Force SSL
- `-Tuning <1-9>` - Scan tuning (file upload, SQLi, XSS, etc.)
- `-output <file>` - Save output
- `-Format <txt|html|csv|xml>` - Output format
- `-timeout <seconds>` - Request timeout

**Features:**
- 6700+ potential vulnerabilities
- CGI scanning
- Version detection
- Misconfigurations
- Default files/programs

**Usage in Code:** `Backend/utils/automated_tools/nikto.py`

**Note:** 60-second timeout implemented to prevent long scans

---

### 4.3 testssl.sh
**Purpose:** SSL/TLS security testing

**Command:**
```bash
wsl -d Ubuntu-22.04 bash -c "yes yes | /path/to/testssl.sh --fast <target>"
```

**Arguments:**
- `--fast` - Fast scan mode
- `--full` - Comprehensive scan
- `-p, --protocols` - Test protocols
- `-S, --server-defaults` - Server defaults
- `-P, --server-preference` - Server preferences
- `-e, --each-cipher` - Test each cipher
- `-E, --cipher-per-proto` - Ciphers per protocol
- `--vulnerable` - Test for vulnerabilities (Heartbleed, POODLE, etc.)

**Checks Performed:**
- SSL/TLS versions
- Cipher strength
- Certificate validation
- Known vulnerabilities (Heartbleed, POODLE, BEAST, CRIME, etc.)
- Forward secrecy
- HSTS, HPKP headers

**Usage in Code:** `Backend/utils/automated_tools/testssl_runner.py`

**Note:** 60-second timeout with auto-kill on timeout

---

### 4.4 WPScan
**Purpose:** WordPress vulnerability scanner

**Command:**
```bash
wsl -d Ubuntu-22.04 wpscan --url <url> --api-token <token> --random-user-agent
```

**Arguments:**
- `--url <url>` - Target WordPress site
- `--api-token <token>` - WPVulnDB API token
- `--enumerate` - Enumerate (plugins, themes, users)
  - `p` - Popular plugins
  - `vp` - Vulnerable plugins
  - `ap` - All plugins
  - `t` - Popular themes
  - `vt` - Vulnerable themes
  - `u` - Users
- `--random-user-agent` - Use random user agent
- `--detection-mode <mixed|passive|aggressive>` - Detection mode
- `--force` - Force scan even if not WordPress
- `--output <file>` - Save output

**Features:**
- WordPress version detection
- Plugin/theme enumeration
- Vulnerable component detection
- Weak password testing
- User enumeration
- Timthumbs detection

**API Token:** Hardcoded in code (should be in .env)

**Usage in Code:** `Backend/utils/automated_tools/wpscan.py`

**Note:** 200-second timeout

---

## 5. 🔎 Directory & File Enumeration

### 5.1 FFuF (Fuzz Faster U Fool)
**Purpose:** Web fuzzing and directory brute-forcing

**Binary Location:** `Backend/tools/ffuf.exe`

**Command:**
```bash
ffuf -w <wordlist> -u <url>/FUZZ -mc 200,300-399,403 -t 200 -ac -of simple
```

**Arguments:**
- `-w <wordlist>` - Wordlist file path
- `-u <url>` - Target URL with FUZZ keyword
- `-mc <codes>` - Match HTTP status codes
- `-fc <codes>` - Filter status codes
- `-t <threads>` - Number of threads (default: 40)
- `-ac` - Auto-calibrate filtering
- `-of <format>` - Output format (json, csv, html, simple)
- `-s` - Silent mode
- `-timeout <sec>` - HTTP timeout
- `-recursion` - Recursive scan
- `-recursion-depth <n>` - Recursion depth

**Wordlist:** `Backend/tools/wordlists/common.txt`

**Usage in Code:** `Backend/ffuf.py`

**Example:**
```bash
ffuf -w common.txt -u https://example.com/FUZZ -mc 200,403 -t 200 -ac
```

---

## 6. 🤖 AI-Powered Analysis

### 6.1 Cohere AI
**Purpose:** CVE lookup, vulnerability analysis, and threat intelligence

**API Usage:**
```python
import cohere
co = cohere.Client(api_key=COHERE_API_KEY)

response = co.chat(
    model="command",
    message=f"Analyze CVE: {cve_id}",
    temperature=0.3
)
```

**Features:**
- CVE detail lookup
- Vulnerability explanation
- Remediation recommendations
- Risk assessment
- Exploitability analysis
- CVSS score interpretation

**Usage in Code:** `Backend/llm/cohere_cve_lookup.py`

**API Limits (Free Tier):**
- 100 calls per minute
- 1000 calls per month

---

## 7. 📊 External APIs

### 7.1 MXToolbox API
**Purpose:** DNS and mail server diagnostics

**Endpoint:** `https://mxtoolbox.com/api/v1/`

**Features:**
- MX record lookup
- Blacklist checking
- DMARC validation
- SPF record checking
- DKIM verification
- SMTP diagnostics

**Authentication:** API key in header

---

### 7.2 DNSDumpster API
**Purpose:** DNS reconnaissance and domain intelligence

**Endpoint:** `https://api.dnsdumpster.com/`

**Features:**
- Subdomain discovery
- DNS records
- Related domains
- Historical data

**Authentication:** API key required

---

## 8. 📝 Summary Table

| Tool | Purpose | Type | Platform | Timeout |
|------|---------|------|----------|---------|
| **Subfinder** | Subdomain discovery | Passive | Binary | None |
| **Knockpy** | DNS enumeration | Passive | Python | None |
| **DNSx** | DNS records | Passive | Binary | None |
| **HTTPx** | HTTP probing | Active | Binary | None |
| **Nmap** | Port scanning | Active | WSL | None |
| **WhatWeb** | Tech detection | Active | System | 30s |
| **Dig** | DNS queries | Passive | WSL | None |
| **cURL** | HTTP requests | Active | WSL | 60s |
| **OWASP ZAP** | Vuln scanning | Active | API | Per scan |
| **Nikto** | Web vuln | Active | WSL | 60s |
| **testssl.sh** | SSL/TLS test | Active | WSL | 60s |
| **WPScan** | WordPress scan | Active | WSL | 200s |
| **FFuF** | Directory fuzzing | Active | Binary | None |
| **Cohere AI** | CVE analysis | AI | API | API limit |

---

## 9. 🔧 Tool Execution Flow

### Knockpy Pipeline
```
1. Knockpy subdomain discovery
2. For each subdomain:
   - DNS resolution
   - Certificate extraction
   - WHOIS lookup
   - HTTP probing
   - WhatWeb fingerprinting
   - Nmap port scanning
   - ZAP vulnerability scanning (if enabled)
```

### Subfinder Pipeline
```
1. Subfinder passive discovery
2. DNSx DNS enrichment
3. HTTPx HTTP probing
4. For each live subdomain:
   - WhatWeb technology detection
   - Certificate analysis
   - ZAP vulnerability scanning (if enabled)
```

---

## 10. 🚀 Adding New Tools

To integrate a new tool:

1. **Create tool wrapper** in `Backend/utils/automated_tools/`
2. **Add command execution** with subprocess
3. **Parse output** to JSON format
4. **Implement timeout** if needed
5. **Add error handling**
6. **Update this documentation**

**Example Template:**
```python
import subprocess

def run_newtool_scan(target):
    cmd = ["wsl", "-d", "Ubuntu-22.04", "newtool", "-target", target]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        return {
            "target": target,
            "output": result.stdout,
            "success": result.returncode == 0
        }
        
    except subprocess.TimeoutExpired:
        return {"error": "Timeout"}
    except Exception as e:
        return {"error": str(e)}
```

---

## 11. 📌 Important Notes

### WSL Integration
Most tools run through WSL (Windows Subsystem for Linux):
- Distribution: Ubuntu-22.04
- Prefix: `wsl -d Ubuntu-22.04`
- Ensures Linux tool compatibility on Windows

### Tool Paths
- **Windows binaries:** `Backend/tools/*.exe`
- **WSL tools:** Installed in Ubuntu-22.04 environment
- **Python tools:** Installed via pip in virtual environment

### Security Considerations
- All tools respect scope limitations
- Timeouts prevent hung processes
- Error handling prevents crashes
- API keys secured in environment variables
- Rate limiting on external APIs

### Performance
- Parallel execution where possible
- Celery for asynchronous tasks
- Progress tracking with WebSockets
- Timeout enforcement

---

## 12. 📚 References

- [Subfinder](https://github.com/projectdiscovery/subfinder)
- [DNSx](https://github.com/projectdiscovery/dnsx)
- [HTTPx](https://github.com/projectdiscovery/httpx)
- [Nmap](https://nmap.org/)
- [OWASP ZAP](https://www.zaproxy.org/)
- [Nikto](https://github.com/sullo/nikto)
- [testssl.sh](https://github.com/drwetter/testssl.sh)
- [WPScan](https://wpscan.com/)
- [FFuF](https://github.com/ffuf/ffuf)
- [WhatWeb](https://github.com/urbanadventurer/WhatWeb)
- [Knockpy](https://github.com/guelfoweb/knock)

---

**Last Updated:** January 7, 2026  
**Maintainer:** Vulnerability Scanner Team
