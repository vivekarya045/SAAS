# Vulnerability Scanner - Complete Tools Documentation

## 📋 Table of Contents
1. [Overview](#overview)
2. [Tools Reference Table](#tools-reference-table)
3. [Detailed Tool Documentation](#detailed-tool-documentation)
4. [Background Job System - Celery & Redis](#background-job-system---celery--redis) **NEW ✨**
5. [Setup Guide](#setup-guide)
6. [Docker Configuration](#docker-configuration)
7. [MCP Integration Guide](#mcp-integration-guide)
8. [Architecture Flowchart](#architecture-flowchart)

---

## Overview

This vulnerability scanner is a comprehensive security testing platform that integrates multiple industry-standard tools to perform automated vulnerability assessments. The system uses a microservices architecture with a React frontend, Flask backend, MongoDB for data storage, and **Celery with Redis for asynchronous task processing and scheduled scans**.

---

## Tools Reference Table

| Tool | Category | Purpose | Input | Output Format | Docker Support |
|------|----------|---------|-------|---------------|----------------|
| **Subfinder** | Reconnaissance | Subdomain enumeration | Domain name | JSON (subdomains list) | ✅ Yes |
| **DNSx** | Reconnaissance | DNS resolution & validation | Subdomain list | JSON (IP addresses, DNS records) | ✅ Yes |
| **HTTPx** | Reconnaissance | HTTP probing & tech detection | URLs/Subdomains | JSON (live hosts, status codes, tech stack) | ✅ Yes |
| **Nuclei** | Vulnerability Scanning | Template-based vuln detection | URLs | JSON (CVEs, vulnerabilities) | ✅ Yes |
| **Nmap** | Network Scanning | Port scanning & service detection | IP addresses | XML/JSON (open ports, services) | ✅ Yes |
| **FFUF** | Fuzzing | Directory/file brute-forcing | URL + wordlist | JSON (discovered paths) | ✅ Yes |
| **OWASP ZAP** | Web App Scanning | Automated web app security testing | Target URL | JSON/XML (vulnerabilities) | ✅ Yes |
| **Nikto** | Web Server Scanning | Web server vulnerability scanning | URL | Text/JSON (server issues) | ✅ Yes |
| **SQLMap** | Database Testing | SQL injection detection | URL + parameters | Text (injection points) | ✅ Yes |
| **WPScan** | CMS Scanning | WordPress vulnerability scanning | WordPress URL | JSON (WP vulnerabilities) | ✅ Yes |
| **TestSSL** | SSL/TLS Testing | SSL/TLS configuration testing | Domain/IP | JSON (SSL issues, ciphers) | ✅ Yes |
| **WhatWeb** | Fingerprinting | Web technology identification | URL | JSON (technologies detected) | ✅ Yes |
| **Knockpy** | DNS Enumeration | Subdomain discovery via wordlist | Domain | JSON (subdomains + certificates) | ✅ Yes |
| **Dig** | DNS Query | DNS record lookup | Domain | Text (DNS records) | ✅ Yes |
| **cURL** | HTTP Testing | HTTP request testing | URL | Text/JSON (response data) | ✅ Yes |

---

## Detailed Tool Documentation

### 1. Subfinder
**File:** `Backend/utils/subfinder_runner.py`, `Backend/utils/subfinder.py`

#### Purpose
Passive subdomain enumeration using multiple sources (certificate transparency, search engines, APIs)

#### Command
```bash
./tools/subfinder -d example.com -o output.txt -json
```

#### Expected Output
```json
{
  "host": "api.example.com",
  "input": "example.com",
  "source": "certspotter"
}
```

#### Error Handling
- **No subdomains found**: Returns empty array `[]`
- **Invalid domain**: Error message with domain validation failure
- **API rate limits**: Logs warning and continues with other sources

#### Integration
```python
# Backend/utils/subfinder_runner.py
async def run_subfinder(domain: str):
    cmd = ["./tools/subfinder", "-d", domain, "-json"]
    process = await asyncio.create_subprocess_exec(...)
    return json.loads(output)
```

---

### 2. DNSx
**File:** Integrated in `Backend/utils/subfinder_enrich.py`

#### Purpose
Fast DNS resolution and validation of discovered subdomains

#### Command
```bash
echo "sub.example.com" | ./tools/dnsx -json -resp
```

#### Expected Output
```json
{
  "host": "sub.example.com",
  "a": ["192.168.1.1"],
  "aaaa": ["2001:db8::1"],
  "cname": ["alias.example.com"]
}
```

#### Error Handling
- **DNS timeout**: Skips unresponsive domains
- **NXDOMAIN**: Marks subdomain as non-existent
- **Network errors**: Retries up to 3 times

---

### 3. HTTPx
**File:** `Backend/utils/subfinder_enrich.py`

#### Purpose
Probes HTTP/HTTPS services and identifies web technologies

#### Command
```bash
echo "https://example.com" | ./tools/httpx -json -tech-detect -status-code
```

#### Expected Output
```json
{
  "url": "https://example.com",
  "status_code": 200,
  "content_length": 1234,
  "technologies": ["Nginx", "React", "Cloudflare"],
  "webserver": "nginx/1.18.0",
  "title": "Example Site"
}
```

#### Error Handling
- **Connection refused**: Marks service as down
- **SSL errors**: Logs certificate issues
- **Timeout**: Skips after 10 seconds

---

### 4. Nuclei
**File:** Integrated in scanning workflow

#### Purpose
Template-based vulnerability detection using YAML templates

#### Command
```bash
./tools/nuclei -u https://example.com -json -o output.json -severity critical,high
```

#### Expected Output
```json
{
  "template_id": "CVE-2021-44228",
  "info": {
    "name": "Apache Log4j RCE",
    "severity": "critical"
  },
  "matched_at": "https://example.com/api",
  "curl_command": "curl -X POST ...",
  "type": "http"
}
```

#### Error Handling
- **No vulnerabilities**: Returns empty results
- **Template errors**: Skips faulty templates
- **Rate limiting**: Adds delays between requests

---

### 5. Nmap
**File:** `Backend/nmap.py`, `Backend/utils/automated_tools/nmap_automate.py`

#### Purpose
Network port scanning and service version detection

#### Command
```bash
nmap -sV -sC -oX output.xml -T4 192.168.1.1
```

#### Expected Output (XML → JSON)
```json
{
  "host": "192.168.1.1",
  "ports": [
    {
      "port": 80,
      "protocol": "tcp",
      "state": "open",
      "service": "http",
      "version": "Apache httpd 2.4.41"
    }
  ]
}
```

#### Error Handling
- **Host unreachable**: Marks as down
- **Firewall blocking**: Reports filtered ports
- **Timeout**: Reduces scan intensity

#### Integration
```python
# Backend/nmap.py
def run_nmap_scan(target: str, scan_type: str = "quick"):
    options = {
        "quick": "-sV -T4",
        "full": "-sV -sC -p- -T4",
        "stealth": "-sS -T2"
    }
    cmd = f"nmap {options[scan_type]} -oX - {target}"
    return subprocess.run(cmd, shell=True, capture_output=True)
```

---

### 6. FFUF
**File:** `Backend/ffuf.py`

#### Purpose
Fast web fuzzer for directory/file brute-forcing

#### Command
```bash
ffuf -u https://example.com/FUZZ -w wordlist.txt -mc 200,301,302 -o output.json -json
```

#### Expected Output
```json
{
  "results": [
    {
      "input": "admin",
      "position": 1,
      "status": 200,
      "length": 4567,
      "url": "https://example.com/admin"
    }
  ]
}
```

#### Error Handling
- **No findings**: Returns empty results array
- **WAF blocking**: Detects and reports rate limiting
- **DNS errors**: Validates URL before fuzzing

#### Integration
```python
# Backend/ffuf.py
async def run_ffuf(url: str, wordlist: str):
    cmd = [
        "ffuf",
        "-u", url + "/FUZZ",
        "-w", wordlist,
        "-mc", "200,301,302,401,403",
        "-json"
    ]
    process = await asyncio.create_subprocess_exec(...)
    return parse_ffuf_output(stdout)
```

---

### 7. OWASP ZAP
**File:** `Backend/zap.py`, `Backend/utils/zap.py`

#### Purpose
Automated web application security testing with spider & active scan

#### Command
```bash
zap-cli quick-scan --self-contained --start-options "-config api.key=SECRET" https://example.com
```

#### Expected Output
```json
{
  "alerts": [
    {
      "alert": "SQL Injection",
      "risk": "High",
      "confidence": "Medium",
      "url": "https://example.com/search?q=test",
      "param": "q",
      "attack": "' OR '1'='1",
      "evidence": "SQL syntax error"
    }
  ]
}
```

#### Error Handling
- **ZAP daemon not running**: Auto-starts ZAP daemon
- **Scan timeout**: Configurable timeout (default 30 min)
- **Authentication required**: Supports session/form auth

---

### 8. Nikto
**File:** `Backend/utils/automated_tools/nikto.py`

#### Purpose
Web server vulnerability and misconfiguration detection

#### Command
```bash
nikto -h https://example.com -Format json -output output.json
```

#### Expected Output
```json
{
  "vulnerabilities": [
    {
      "id": "000123",
      "method": "GET",
      "msg": "Server may leak inodes via ETags",
      "OSVDB": "3233"
    }
  ]
}
```

#### Error Handling
- **SSL errors**: Option to test with `-ssl`
- **Server timeout**: Adjustable timeout values
- **No vulnerabilities**: Returns minimal server info

---

### 9. SQLMap
**File:** `Backend/utils/automated_tools/sqlmap.py`

#### Purpose
Automatic SQL injection detection and exploitation

#### Command
```bash
sqlmap -u "https://example.com/page?id=1" --batch --random-agent --output-dir=output
```

#### Expected Output (Text)
```
Parameter: id (GET)
    Type: boolean-based blind
    Title: AND boolean-based blind - WHERE or HAVING clause
    Payload: id=1 AND 1=1
```

#### Error Handling
- **No injection found**: Reports "not injectable"
- **WAF detected**: Tries tamper scripts
- **Session lost**: Can save/resume sessions

---

### 10. WPScan
**File:** `Backend/utils/automated_tools/wpscan.py`

#### Purpose
WordPress security scanner for core/plugin/theme vulnerabilities

#### Command
```bash
wpscan --url https://example.com --api-token TOKEN --format json --output output.json
```

#### Expected Output
```json
{
  "version": {
    "number": "5.8.1",
    "status": "outdated"
  },
  "vulnerabilities": [
    {
      "title": "WordPress 5.8.1 - XSS",
      "references": {
        "cve": ["CVE-2021-12345"]
      }
    }
  ],
  "plugins": {
    "plugin-name": {
      "version": "1.2.3",
      "vulnerabilities": []
    }
  }
}
```

#### Error Handling
- **Not a WordPress site**: Early detection and exit
- **API token missing**: Limited scan without token
- **Rate limiting**: Respects API limits

---

### 11. TestSSL
**File:** `Backend/utils/automated_tools/testssl_runner.py`

#### Purpose
SSL/TLS configuration testing and vulnerability detection

#### Command
```bash
testssl.sh --json --severity HIGH --fast https://example.com:443
```

#### Expected Output
```json
{
  "scanResult": [
    {
      "id": "heartbleed",
      "severity": "CRITICAL",
      "finding": "not vulnerable"
    },
    {
      "id": "TLS1_2",
      "severity": "OK",
      "finding": "offered"
    }
  ]
}
```

#### Error Handling
- **Port closed**: Reports connection failure
- **Non-SSL service**: Validates HTTPS first
- **Certificate errors**: Detailed cert analysis

---

### 12. WhatWeb
**File:** `Backend/utils/whatweb.py`, `Backend/utils/automated_tools/whatweb.py`

#### Purpose
Web technology fingerprinting and identification

#### Command
```bash
whatweb --log-json=output.json -a 3 https://example.com
```

#### Expected Output
```json
{
  "target": "https://example.com",
  "http_status": 200,
  "plugins": {
    "Nginx": {
      "version": ["1.18.0"]
    },
    "React": {},
    "Cloudflare": {}
  }
}
```

#### Error Handling
- **Connection refused**: Marks as unreachable
- **Timeout**: Adjustable with `-t` flag
- **No tech detected**: Returns basic HTTP info

---

### 13. Knockpy
**File:** `Backend/utils/knockpy_runner.py`

#### Purpose
Subdomain enumeration via wordlist brute-forcing with certificate data

#### Command
```bash
knockpy example.com --json --output results.json
```

#### Expected Output
```json
{
  "example.com": {
    "subdomains": [
      {
        "subdomain": "mail.example.com",
        "ipaddress": ["192.168.1.10"],
        "server": "Apache"
      }
    ]
  }
}
```

#### Error Handling
- **DNS timeout**: Skips unresponsive entries
- **No results**: Empty subdomain list
- **Rate limiting**: Built-in delay mechanism

---

## Background Job System - Celery & Redis

### Overview

**Added:** January 15, 2026

The vulnerability scanner now includes a complete background job processing system using **Celery** (distributed task queue) and **Redis** (message broker). This enables non-blocking scans, scheduled periodic tasks, and scalable architecture.

### Components

#### 1. Redis - Message Broker
- **Version**: 7-alpine
- **Port**: 6379
- **Purpose**: Message broker for Celery, stores task results
- **Container**: `redis`

#### 2. Celery Worker
- **Concurrency**: 12 workers (prefork)
- **Purpose**: Executes background scan tasks
- **Container**: `celery-worker`
- **Command**: `celery -A tasks worker --loglevel=info`

#### 3. Celery Beat
- **Purpose**: Scheduler for periodic tasks
- **Container**: `celery-beat`
- **Command**: `celery -A tasks beat --loglevel=info`
- **Schedule**: Daily scan at 3:40 PM IST

### Task Definition

**File**: `Backend/tasks.py`

```python
from celery import Celery
from pymongo import MongoClient
from utils.scanner_task_runner import run_scan_once
from celery.schedules import crontab
import os

# Celery configuration
broker_url = os.getenv('CELERY_BROKER_URL', 'redis://redis:6379/0')
result_backend = os.getenv('CELERY_RESULT_BACKEND', 'redis://redis:6379/0')
app = Celery("scanner_tasks", broker=broker_url, backend=result_backend)
app.conf.timezone = os.getenv('TZ', 'Asia/Kolkata')

# MongoDB connection
mongo_uri = os.getenv('MONGO_URI', 'mongodb://mongo:27017/')
client = MongoClient(mongo_uri)
db = client["subdomain_scanner"]
collection = db["scan_results_subfinder"]

@app.task(name="periodic_subdomain_scan")
def periodic_subdomain_scan(domain=None):
    """
    Scan a domain for subdomains. 
    If domain is not provided, uses AUTO_SCAN_DOMAIN from environment.
    """
    if not domain:
        domain = os.getenv('AUTO_SCAN_DOMAIN', 'iitm.ac.in')
    return run_scan_once(domain, collection)

# Scheduled task configuration
app.conf.beat_schedule = {
    'run-auto-scan-daily-at-3-30pm': {
        'task': 'periodic_subdomain_scan',
        'schedule': crontab(minute=40, hour=15),  # 3:40 PM IST
    }
}
```

### Scan Runner with Improved Logging

**File**: `Backend/utils/scanner_task_runner.py`

**Key Features:**
- ✅ Clear emoji-based logging (✅ success, ❌ error, ⚠️ warning, 🔍 info)
- ✅ Tool existence validation
- ✅ Progress indicators (subdomain 1/5)
- ✅ Detailed error messages
- ✅ Fixed subprocess calls (removed `shell=True`)

**Example Log Output:**
```
[AUTO-SCAN] ✅ Starting scan session: 20260115151710_ce5b... for domain: example.com
[AUTO-SCAN] 📍 Using tools from: /app/tools
[AUTO-SCAN] 🔍 Running subfinder for domain: example.com
[AUTO-SCAN] ✅ Found 5 subdomains
[AUTO-SCAN] 🔄 Processing subdomain 1/5: api.example.com
[AUTO-SCAN]   ✅ DNSX completed for api.example.com
[AUTO-SCAN]   ✅ HTTPX completed for api.example.com
[AUTO-SCAN]   🔍 Running Nuclei scan for https://api.example.com
[AUTO-SCAN]   ✅ Nuclei found 2 vulnerabilities
[AUTO-SCAN]   ✅ Saved to MongoDB (1/5)
[AUTO-SCAN] 🎉 SCAN COMPLETED for example.com
[AUTO-SCAN] 📊 Results: 5/5 subdomains stored successfully
[AUTO-SCAN] 🆔 Scan ID: 20260115151710_ce5b67d6-60ac-43ac-b2d2-5eb624ff2cf2
```

### API Endpoints

**File**: `Backend/main.py`

#### 1. Trigger Background Scan

```python
@app.route('/api/trigger_background_scan', methods=['POST'])
@jwt_required()
def trigger_background_scan():
    data = request.get_json() or {}
    domain = data.get('domain')
    
    task = periodic_subdomain_scan.delay(domain)
    
    return jsonify({
        "status": "success",
        "message": f"Background scan queued for domain: {domain or 'default from .env'}",
        "task_id": task.id
    }), 202
```

**Usage:**
```bash
curl -X POST http://localhost:5000/api/trigger_background_scan \
  -H "Authorization: Bearer <jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{"domain": "example.com"}'
```

**Response:**
```json
{
  "status": "success",
  "message": "Background scan queued for domain: example.com",
  "task_id": "6356dd8d-ff14-4e79-bb2e-4091e1699638"
}
```

#### 2. Check Scan Status

```python
@app.route('/api/background_scan_status/<task_id>', methods=['GET'])
@jwt_required()
def background_scan_status(task_id):
    from celery.result import AsyncResult
    task = AsyncResult(task_id, app=periodic_subdomain_scan.app)
    
    if task.state == 'SUCCESS':
        response = {
            'status': 'completed',
            'result': task.result
        }
    # ... other states
    
    return jsonify(response)
```

**Usage:**
```bash
curl http://localhost:5000/api/background_scan_status/6356dd8d-ff14-4e79-bb2e-4091e1699638 \
  -H "Authorization: Bearer <jwt_token>"
```

**Response:**
```json
{
  "status": "completed",
  "result": {
    "status": "completed",
    "domain": "example.com",
    "subdomains_found": 5,
    "subdomains_stored": 5,
    "scan_id": "20260115151710_ce5b67d6-60ac-43ac-b2d2-5eb624ff2cf2"
  }
}
```

### Docker Configuration

**File**: `docker-compose.yml`

```yaml
services:
  redis:
    image: redis:7-alpine
    container_name: redis
    ports:
      - "6379:6379"
    restart: unless-stopped

  celery-worker:
    build:
      context: .
      dockerfile: Dockerfile.backend
    container_name: celery-worker
    command: celery -A tasks worker --loglevel=info
    volumes:
      - ./Backend:/app
    depends_on:
      - redis
      - mongo
    env_file:
      - .env
    environment:
      - MONGO_URI=mongodb://mongo:27017/
      - CELERY_BROKER_URL=redis://redis:6379/0
    restart: unless-stopped

  celery-beat:
    build:
      context: .
      dockerfile: Dockerfile.backend
    container_name: celery-beat
    command: celery -A tasks beat --loglevel=info
    volumes:
      - ./Backend:/app
    depends_on:
      - redis
      - mongo
      - celery-worker
    env_file:
      - .env
    environment:
      - MONGO_URI=mongodb://mongo:27017/
      - CELERY_BROKER_URL=redis://redis:6379/0
    restart: unless-stopped
```

### Environment Configuration

**File**: `.env`

```env
# Celery & Redis Configuration
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
TZ=Asia/Kolkata

# Auto Scan Configuration
AUTO_SCAN_DOMAIN=ds.study.iitm.ac.in
```

### Monitoring Commands

```bash
# Check running containers
docker ps

# View Celery worker logs (real-time)
docker logs celery-worker -f

# View Celery beat scheduler logs
docker logs celery-beat -f

# Check Redis connectivity
docker exec -it redis redis-cli ping
# Expected output: PONG

# Manually trigger a scan from within container
docker exec celery-worker python -c "from tasks import periodic_subdomain_scan; periodic_subdomain_scan.delay('example.com')"

# Restart Celery services
docker-compose restart celery-worker celery-beat

# View last 50 lines of worker logs
docker logs celery-worker --tail 50
```

### Task States

| State | Description |
|-------|-------------|
| `PENDING` | Task waiting to be executed |
| `STARTED` | Task is currently running |
| `SUCCESS` | Task completed successfully |
| `FAILURE` | Task failed with error |
| `RETRY` | Task is being retried |

### Benefits

✅ **Non-blocking API** - Returns immediately, scan runs in background  
✅ **Scheduled Scans** - Automatic periodic scans  
✅ **Scalability** - Multiple workers can process tasks in parallel  
✅ **Result Tracking** - Check task status anytime  
✅ **Persistence** - Results stored in Redis and MongoDB  
✅ **Clear Logging** - Emoji-based progress indicators  
✅ **Error Handling** - Detailed error messages with context  

### Troubleshooting

**Issue**: Celery worker not starting
```bash
# Check logs
docker logs celery-worker

# Common issue: Redis not accessible
docker exec celery-worker ping redis -c 2
```

**Issue**: Task stuck in PENDING
```bash
# Restart workers
docker-compose restart celery-worker celery-beat

# Check Redis connection
docker exec -it redis redis-cli
> PING
> KEYS *
```

**Issue**: Scheduled task not running
```bash
# Check celery-beat logs
docker logs celery-beat -f

# Verify schedule in tasks.py
docker exec celery-beat cat /app/tasks.py | grep beat_schedule
```

---

## Setup Guide

### Prerequisites
- **Operating System**: Linux (Ubuntu 20.04+) or Docker
- **Python**: 3.9+
- **Node.js**: 16+
- **Docker**: 20.10+ (for containerized deployment)
- **Redis**: For Celery task queue
- **MongoDB**: For data storage

---

### Step-by-Step Installation

#### Step 1: Clone Repository
```bash
git clone <repository-url>
cd Vulnerability_Scanner
```

#### Step 2: Install Backend Dependencies
```bash
cd Backend
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

#### Step 3: Download Security Tools
```bash
chmod +x download_tools.sh
./download_tools.sh
```

This script downloads:
- Subfinder
- DNSx
- HTTPx
- Nuclei
- And updates nuclei templates

#### Step 4: Install System Tools
```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y nmap nikto sqlmap wpscan testssl.sh whatweb

# Or use Docker (recommended)
```

#### Step 5: Install OWASP ZAP
```bash
# Download from https://www.zaproxy.org/download/
# Or use Docker image
docker pull owasp/zap2docker-stable
```

#### Step 6: Install Frontend Dependencies
```bash
cd ../Frontend
npm install
```

#### Step 7: Configure Environment Variables
```bash
# Backend/.env
DATABASE_URL=postgresql://user:password@localhost:5432/vulnscanner
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-secret-key-here
API_KEYS_COHERE=your-cohere-api-key
```

#### Step 8: Initialize Database
```bash
cd Backend
python -c "from scanner.db import init_db; init_db()"
```

#### Step 9: Start Services

**Without Docker:**
```bash
# Terminal 1: Start Redis
redis-server

# Terminal 2: Start Backend
cd Backend
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 3: Start Celery Worker
cd Backend
celery -A tasks worker --loglevel=info

# Terminal 4: Start Celery Beat (scheduler)
cd Backend
celery -A tasks beat --loglevel=info

# Terminal 5: Start Frontend
cd Frontend
npm run dev
```

**With Docker (Recommended):**
```bash
docker-compose up -d
```

---

## Docker Configuration

### Complete Docker Setup

#### 1. Backend Dockerfile
**File:** `Dockerfile.backend`

```dockerfile
FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    nmap \
    nikto \
    sqlmap \
    whatweb \
    curl \
    wget \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy backend files
COPY Backend/ /app/

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Download security tools
RUN chmod +x download_tools.sh && ./download_tools.sh

# Install OWASP ZAP (optional)
RUN wget -q https://github.com/zaproxy/zaproxy/releases/download/v2.12.0/ZAP_2.12.0_Linux.tar.gz \
    && tar -xzf ZAP_2.12.0_Linux.tar.gz \
    && rm ZAP_2.12.0_Linux.tar.gz

# Expose port
EXPOSE 8000

# Start command
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### 2. Frontend Dockerfile
**File:** `Dockerfile.frontend`

```dockerfile
FROM node:16-alpine AS builder

WORKDIR /app

COPY Frontend/package*.json ./
RUN npm ci

COPY Frontend/ ./
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY Frontend/nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

#### 3. Docker Compose Configuration
**File:** `docker-compose.yml`

```yaml
version: '3.8'

services:
  # PostgreSQL Database
  postgres:
    image: postgres:13-alpine
    container_name: vulnscanner_db
    environment:
      POSTGRES_DB: vulnscanner
      POSTGRES_USER: scanner
      POSTGRES_PASSWORD: secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    networks:
      - vulnscanner_network

  # Redis for Celery
  redis:
    image: redis:7-alpine
    container_name: vulnscanner_redis
    ports:
      - "6379:6379"
    networks:
      - vulnscanner_network

  # Backend API
  backend:
    build:
      context: .
      dockerfile: Dockerfile.backend
    container_name: vulnscanner_backend
    environment:
      DATABASE_URL: postgresql://scanner:secure_password@postgres:5432/vulnscanner
      REDIS_URL: redis://redis:6379/0
      SECRET_KEY: ${SECRET_KEY}
      API_KEYS_COHERE: ${API_KEYS_COHERE}
    ports:
      - "8000:8000"
    depends_on:
      - postgres
      - redis
    volumes:
      - ./Backend:/app
      - scan_results:/app/results
    networks:
      - vulnscanner_network

  # Celery Worker
  celery_worker:
    build:
      context: .
      dockerfile: Dockerfile.backend
    container_name: vulnscanner_celery_worker
    command: celery -A tasks worker --loglevel=info --concurrency=4
    environment:
      DATABASE_URL: postgresql://scanner:secure_password@postgres:5432/vulnscanner
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - postgres
      - redis
      - backend
    volumes:
      - ./Backend:/app
      - scan_results:/app/results
    networks:
      - vulnscanner_network

  # Celery Beat (Scheduler)
  celery_beat:
    build:
      context: .
      dockerfile: Dockerfile.backend
    container_name: vulnscanner_celery_beat
    command: celery -A tasks beat --loglevel=info
    environment:
      DATABASE_URL: postgresql://scanner:secure_password@postgres:5432/vulnscanner
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - postgres
      - redis
      - backend
    volumes:
      - ./Backend:/app
    networks:
      - vulnscanner_network

  # Frontend
  frontend:
    build:
      context: .
      dockerfile: Dockerfile.frontend
    container_name: vulnscanner_frontend
    ports:
      - "3000:80"
    depends_on:
      - backend
    networks:
      - vulnscanner_network

  # OWASP ZAP (Optional)
  zap:
    image: owasp/zap2docker-stable
    container_name: vulnscanner_zap
    command: zap.sh -daemon -host 0.0.0.0 -port 8080 -config api.key=zapapikey
    ports:
      - "8080:8080"
    networks:
      - vulnscanner_network

volumes:
  postgres_data:
  scan_results:

networks:
  vulnscanner_network:
    driver: bridge
```

#### 4. Environment Variables
**File:** `.env`

```bash
# Database
POSTGRES_DB=vulnscanner
POSTGRES_USER=scanner
POSTGRES_PASSWORD=secure_password
DATABASE_URL=postgresql://scanner:secure_password@postgres:5432/vulnscanner

# Redis
REDIS_URL=redis://redis:6379/0

# Security
SECRET_KEY=your-super-secret-key-change-this

# API Keys
API_KEYS_COHERE=your-cohere-api-key
WPSCAN_API_TOKEN=your-wpscan-token

# ZAP Configuration
ZAP_API_KEY=zapapikey
ZAP_URL=http://zap:8080

# Feature Flags
ENABLE_AUTOMATED_SCANS=true
MAX_CONCURRENT_SCANS=5
```

#### 5. Docker Commands Reference

```bash
# Build and start all services
docker-compose up -d --build

# View logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f celery_worker

# Stop all services
docker-compose down

# Stop and remove volumes (clean slate)
docker-compose down -v

# Restart a specific service
docker-compose restart backend

# Execute command in container
docker-compose exec backend python manage.py

# Scale Celery workers
docker-compose up -d --scale celery_worker=4

# Check service status
docker-compose ps

# View resource usage
docker stats
```

---

## MCP Integration Guide

### What is MCP?
Model Context Protocol (MCP) is a standardized protocol for connecting AI models with external tools and data sources.

### Architecture for MCP Integration

```
┌─────────────────┐
│   MCP Client    │
│   (AI Model)    │
└────────┬────────┘
         │
         │ MCP Protocol
         │
┌────────▼────────────────────────┐
│   MCP Server (FastAPI)          │
│   - Tool Registry               │
│   - Authentication              │
│   - Rate Limiting               │
└────────┬────────────────────────┘
         │
    ┌────┴────┬────────┬────────┐
    ▼         ▼        ▼        ▼
┌────────┐ ┌────┐  ┌────┐  ┌────┐
│Subfinder│ │Nmap│  │ZAP │  │etc │
└─────────┘ └────┘  └────┘  └────┘
```

### Step 1: Create MCP Server Endpoint

**File:** `Backend/mcp_server.py`

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List
import asyncio

app = FastAPI(title="Vulnerability Scanner MCP Server")

class MCPRequest(BaseModel):
    tool: str
    parameters: Dict[str, Any]
    
class MCPResponse(BaseModel):
    success: bool
    data: Any
    error: str = None

# Tool Registry
AVAILABLE_TOOLS = {
    "subfinder": {
        "description": "Enumerate subdomains",
        "parameters": {
            "domain": "string (required)"
        },
        "handler": "run_subfinder"
    },
    "nmap": {
        "description": "Port scanning",
        "parameters": {
            "target": "string (required)",
            "scan_type": "string (optional: quick/full/stealth)"
        },
        "handler": "run_nmap_scan"
    },
    # Add all other tools...
}

@app.get("/mcp/tools")
async def list_tools():
    """List all available tools for MCP clients"""
    return {
        "tools": AVAILABLE_TOOLS,
        "version": "1.0.0",
        "protocol": "MCP"
    }

@app.post("/mcp/execute")
async def execute_tool(request: MCPRequest):
    """Execute a tool via MCP"""
    try:
        if request.tool not in AVAILABLE_TOOLS:
            raise HTTPException(status_code=404, detail="Tool not found")
        
        # Dynamic tool execution
        handler = AVAILABLE_TOOLS[request.tool]["handler"]
        result = await globals()[handler](**request.parameters)
        
        return MCPResponse(
            success=True,
            data=result
        )
    except Exception as e:
        return MCPResponse(
            success=False,
            data=None,
            error=str(e)
        )
```

### Step 2: Tool Wrapper Functions

```python
# Backend/mcp_tools.py
async def run_subfinder(domain: str):
    """MCP wrapper for Subfinder"""
    from utils.subfinder_runner import run_subfinder as sf
    result = await sf(domain)
    return {
        "tool": "subfinder",
        "domain": domain,
        "subdomains": result,
        "count": len(result)
    }

async def run_nmap_scan(target: str, scan_type: str = "quick"):
    """MCP wrapper for Nmap"""
    from nmap import run_nmap_scan as nmap
    result = nmap(target, scan_type)
    return {
        "tool": "nmap",
        "target": target,
        "scan_type": scan_type,
        "results": result
    }

# Add wrappers for all tools...
```

### Step 3: MCP Client Example

```python
# mcp_client_example.py
import requests

MCP_SERVER_URL = "http://localhost:8000/mcp"

def call_tool(tool_name: str, parameters: dict):
    response = requests.post(
        f"{MCP_SERVER_URL}/execute",
        json={
            "tool": tool_name,
            "parameters": parameters
        }
    )
    return response.json()

# Example usage
result = call_tool("subfinder", {"domain": "example.com"})
print(result)
```

### Step 4: Add MCP to Docker Compose

```yaml
# Add to docker-compose.yml
  mcp_server:
    build:
      context: .
      dockerfile: Dockerfile.backend
    container_name: vulnscanner_mcp
    command: uvicorn mcp_server:app --host 0.0.0.0 --port 8001
    ports:
      - "8001:8001"
    environment:
      DATABASE_URL: postgresql://scanner:secure_password@postgres:5432/vulnscanner
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - postgres
      - redis
    networks:
      - vulnscanner_network
```

### Step 5: Security & Authentication

```python
# Backend/mcp_auth.py
from fastapi import Header, HTTPException

async def verify_mcp_token(x_mcp_token: str = Header()):
    if x_mcp_token != os.getenv("MCP_API_KEY"):
        raise HTTPException(status_code=401, detail="Invalid MCP token")
    return x_mcp_token

# Use in endpoints
@app.post("/mcp/execute")
async def execute_tool(
    request: MCPRequest,
    token: str = Depends(verify_mcp_token)
):
    # ... execution code
```

---

## Tool Comparison Table

| Feature | Subfinder | Nuclei | Nmap | FFUF | ZAP | SQLMap |
|---------|-----------|--------|------|------|-----|--------|
| **Speed** | Fast | Medium | Slow | Fast | Slow | Medium |
| **Accuracy** | High | High | Very High | Medium | High | High |
| **False Positives** | Low | Low | Very Low | Medium | Medium | Low |
| **Resource Usage** | Low | Medium | High | Medium | High | Medium |
| **Stealth** | High | Medium | Configurable | Low | Low | Medium |
| **Automation** | Easy | Easy | Easy | Easy | Medium | Medium |
| **Output Quality** | Excellent | Excellent | Excellent | Good | Excellent | Good |

---

## Error Handling Table

| Error Type | Subfinder | Nmap | ZAP | General Solution |
|------------|-----------|------|-----|------------------|
| **Timeout** | Skip domain | Reduce -T value | Increase timeout | Retry with backoff |
| **Rate Limit** | Wait & retry | Add delay | Use throttle | Implement queue |
| **Auth Required** | N/A | N/A | Configure auth | Add credentials |
| **Network Error** | Retry 3x | Check firewall | Check proxy | Validate network |
| **Invalid Input** | Validate domain | Validate IP | Validate URL | Input sanitization |
| **Tool Missing** | Check PATH | Install nmap | Start ZAP daemon | Verify installation |
| **Permission Denied** | Check file perms | Use sudo | Check API key | Fix permissions |

---

## Architecture Flowchart

```mermaid
graph TD
    A[User Interface - React Frontend] -->|HTTP Request| B[FastAPI Backend]
    B -->|Queue Task| C[Celery Task Queue]
    C -->|Store in| D[(Redis)]
    C -->|Process Task| E[Celery Worker]
    
    E -->|Reconnaissance Phase| F{Tool Selection}
    
    F -->|Domain Input| G[Subfinder]
    G -->|Subdomains List| H[DNSx Resolution]
    H -->|Validated Subdomains| I[HTTPx Probing]
    I -->|Live Hosts| J[Technology Detection]
    
    F -->|Network Scan| K[Nmap]
    K -->|Port/Service Info| L[Service Analysis]
    
    F -->|Web Fuzzing| M[FFUF]
    M -->|Directory Discovery| N[Path Validation]
    
    F -->|Web App Scan| O[OWASP ZAP]
    O -->|Spider + Active Scan| P[Vulnerability Detection]
    
    F -->|Specific Tests| Q{Target Type}
    Q -->|WordPress| R[WPScan]
    Q -->|SSL/TLS| S[TestSSL]
    Q -->|SQL Injection| T[SQLMap]
    Q -->|Web Tech| U[WhatWeb]
    Q -->|Web Server| V[Nikto]
    
    J -->|URLs| W[Nuclei]
    L -->|Endpoints| W
    N -->|Paths| W
    W -->|CVE Detection| X[Vulnerability Database]
    
    P -->|Findings| Y[Results Aggregator]
    R -->|WP Vulns| Y
    S -->|SSL Issues| Y
    T -->|SQL Vulns| Y
    U -->|Tech Stack| Y
    V -->|Server Issues| Y
    X -->|CVEs| Y
    
    Y -->|Store Results| Z[(PostgreSQL/MongoDB)]
    Z -->|Query Results| B
    B -->|Response| A
    
    AA[Celery Beat Scheduler] -->|Periodic Tasks| C
    
    AB[MCP Server] -->|Tool Registry| AC[MCP Protocol]
    AC -->|AI Model Integration| E
    
    AD[Docker Compose] -.->|Orchestrates| B
    AD -.->|Orchestrates| C
    AD -.->|Orchestrates| D
    AD -.->|Orchestrates| E
    AD -.->|Orchestrates| Z
    
    style A fill:#e1f5ff
    style B fill:#fff3e0
    style E fill:#f3e5f5
    style Y fill:#e8f5e9
    style Z fill:#fce4ec
    style AB fill:#fff9c4
```

### Detailed Flow Explanation

#### 1. **User Request Flow**
```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant B as Backend API
    participant C as Celery
    participant W as Worker
    participant T as Tools
    participant DB as Database
    
    U->>F: Submit Scan Request
    F->>B: POST /api/scan/start
    B->>DB: Create Scan Record
    B->>C: Queue Scan Task
    B-->>F: Task ID
    F-->>U: Scan Started
    
    C->>W: Assign Task
    W->>T: Execute Subfinder
    T-->>W: Subdomains
    W->>T: Execute DNSx
    T-->>W: IP Addresses
    W->>T: Execute HTTPx
    T-->>W: Live Hosts
    W->>T: Execute Nuclei
    T-->>W: Vulnerabilities
    
    W->>DB: Store Results
    
    loop Polling
        F->>B: GET /api/scan/status/{id}
        B->>DB: Query Status
        DB-->>B: Current Status
        B-->>F: Status Update
        F-->>U: Progress Display
    end
    
    W->>DB: Mark Complete
    F->>B: GET /api/scan/results/{id}
    B->>DB: Fetch Results
    DB-->>B: Full Results
    B-->>F: Formatted Data
    F-->>U: Display Report
```

#### 2. **Tool Execution Pipeline**
```mermaid
graph LR
    A[Input: Domain] --> B[Phase 1: Subdomain Discovery]
    B --> B1[Subfinder - Passive]
    B --> B2[Knockpy - Active]
    
    B1 --> C[Phase 2: Validation]
    B2 --> C
    
    C --> C1[DNSx - Resolve]
    C1 --> C2[HTTPx - Probe]
    
    C2 --> D[Phase 3: Network Mapping]
    D --> D1[Nmap - Port Scan]
    D1 --> D2[Service Detection]
    
    C2 --> E[Phase 4: Web Analysis]
    E --> E1[WhatWeb - Tech ID]
    E --> E2[FFUF - Dir Discovery]
    
    D2 --> F[Phase 5: Vulnerability Scanning]
    E1 --> F
    E2 --> F
    
    F --> F1[Nuclei - CVE Detection]
    F --> F2[ZAP - Web App Scan]
    F --> F3[Nikto - Server Scan]
    
    F1 --> G[Phase 6: Specialized Tests]
    F2 --> G
    F3 --> G
    
    G --> G1{Target Check}
    G1 -->|WordPress| G2[WPScan]
    G1 -->|Has Forms| G3[SQLMap]
    G1 -->|HTTPS| G4[TestSSL]
    
    G2 --> H[Results Aggregation]
    G3 --> H
    G4 --> H
    
    H --> I[Report Generation]
    I --> J[Dashboard Display]
```

#### 3. **MCP Integration Architecture**
```mermaid
graph TD
    A[AI Model / LLM] -->|MCP Protocol| B[MCP Server]
    
    B --> C{Request Router}
    C -->|Tool Discovery| D[Tool Registry]
    C -->|Tool Execution| E[Task Manager]
    C -->|Result Query| F[Result Handler]
    
    D -->|List Tools| G[Tool Metadata]
    G -->|Return| A
    
    E -->|Route to Worker| H[Celery Queue]
    H --> I[Tool Executor]
    
    I --> J[Subfinder]
    I --> K[Nmap]
    I --> L[Nuclei]
    I --> M[Other Tools]
    
    J -->|Results| N[Result Processor]
    K -->|Results| N
    L -->|Results| N
    M -->|Results| N
    
    N -->|Store| O[(Database)]
    O -->|Fetch| F
    F -->|Return| A
    
    P[Authentication] -->|Verify| B
    Q[Rate Limiter] -->|Control| B
    R[Logger] -->|Monitor| B
```

#### 4. **Docker Container Communication**
```mermaid
graph TB
    subgraph "Docker Network: vulnscanner_network"
        A[Nginx - Port 3000]
        B[Backend API - Port 8000]
        C[MCP Server - Port 8001]
        D[PostgreSQL - Port 5432]
        E[Redis - Port 6379]
        F[Celery Worker 1]
        G[Celery Worker 2]
        H[Celery Beat]
        I[OWASP ZAP - Port 8080]
    end
    
    J[External User] -->|HTTP| A
    A -->|Proxy API Calls| B
    A -->|Proxy MCP Calls| C
    
    B -->|Query/Store| D
    B -->|Queue Tasks| E
    C -->|Queue Tasks| E
    
    E -->|Pull Tasks| F
    E -->|Pull Tasks| G
    
    F -->|Execute Scans| K[Security Tools Volume]
    G -->|Execute Scans| K
    
    F -->|Store Results| D
    G -->|Store Results| D
    
    H -->|Schedule Tasks| E
    
    F -->|ZAP Scan| I
    G -->|ZAP Scan| I
    
    L[Volume: postgres_data] -.->|Persist| D
    M[Volume: scan_results] -.->|Store| K
```

---

## Quick Reference Commands

### Development Mode
```bash
# Start backend
cd Backend && uvicorn main:app --reload

# Start Celery worker
cd Backend && celery -A tasks worker --loglevel=info

# Start frontend
cd Frontend && npm run dev
```

### Production Mode (Docker)
```bash
# Full deployment
docker-compose up -d --build

# View logs
docker-compose logs -f

# Scale workers
docker-compose up -d --scale celery_worker=5

# Health check
curl http://localhost:8000/health
```

### Tool Testing
```bash
# Test Subfinder
./Backend/tools/subfinder -d example.com -json

# Test Nmap
nmap -sV -T4 scanme.nmap.org

# Test Nuclei
./Backend/tools/nuclei -u https://example.com -t cves/

# Test FFUF
ffuf -u https://example.com/FUZZ -w wordlist.txt
```

### Database Management
```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U scanner -d vulnscanner

# Backup database
docker-compose exec postgres pg_dump -U scanner vulnscanner > backup.sql

# Restore database
docker-compose exec -T postgres psql -U scanner vulnscanner < backup.sql
```

---

## Performance Optimization Table

| Component | Default | Optimized | Tuning Parameter |
|-----------|---------|-----------|------------------|
| Celery Workers | 1 | 4-8 | `--concurrency` |
| Nmap Timing | T3 | T4 | `-T4` flag |
| Nuclei Rate | 150/s | 300/s | `-rate-limit` |
| FFUF Threads | 40 | 100 | `-t 100` |
| Redis Max Memory | 512MB | 2GB | `maxmemory` config |
| PostgreSQL Connections | 100 | 200 | `max_connections` |

---

## Troubleshooting Guide

| Issue | Possible Cause | Solution |
|-------|---------------|----------|
| Tools not found | PATH issue | Check `which subfinder` or add to PATH |
| Celery tasks stuck | Redis connection | Verify Redis: `redis-cli ping` |
| ZAP scan fails | Daemon not running | Start ZAP: `docker-compose up zap` |
| High CPU usage | Too many workers | Reduce concurrency |
| Slow scans | Network throttling | Adjust rate limits |
| Database locked | Concurrent writes | Enable WAL mode (SQLite) or use PostgreSQL |
| Port conflicts | Service already running | Change ports in docker-compose.yml |

---

## Security Best Practices

1. **API Key Management**: Store in environment variables, never in code
2. **Rate Limiting**: Implement on all public endpoints
3. **Input Validation**: Sanitize all user inputs (domains, URLs)
4. **Output Sanitization**: Prevent XSS in reports
5. **Tool Sandboxing**: Run scanners in isolated containers
6. **Least Privilege**: Tools run with minimal permissions
7. **Audit Logging**: Log all scan requests and results
8. **Data Encryption**: Encrypt sensitive data at rest
9. **Authentication**: JWT tokens with expiration
10. **Network Isolation**: Use Docker networks for internal communication

---

## Future MCP Enhancements

### Planned Features
1. **Real-time Streaming**: WebSocket support for live scan results
2. **AI-Powered Analysis**: LLM integration for vulnerability explanation
3. **Auto-Remediation**: Suggested fixes via AI
4. **Custom Tool Plugins**: User-defined tool integration
5. **Collaborative Scanning**: Multi-user scan coordination
6. **Advanced Reporting**: PDF/HTML generation with charts
7. **Compliance Checking**: OWASP Top 10, CWE mapping
8. **Threat Intelligence**: CVE enrichment from external sources

---

## Conclusion

This vulnerability scanner provides a comprehensive, dockerized security testing platform with:

✅ **15+ Industry-standard tools** integrated  
✅ **Complete Docker setup** for easy deployment  
✅ **MCP-ready architecture** for AI integration  
✅ **Scalable Celery workers** for concurrent scanning  
✅ **Professional reporting** with detailed findings  
✅ **Production-ready** with error handling & logging  

**Next Steps:**
1. Deploy using `docker-compose up -d`
2. Configure environment variables
3. Test individual tools
4. Integrate with MCP server
5. Connect AI models for automated analysis

---

**Document Version:** 1.0.0  
**Last Updated:** January 14, 2026  
**Maintained By:** Vulnerability Scanner Team
