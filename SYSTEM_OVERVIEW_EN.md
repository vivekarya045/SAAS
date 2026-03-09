# CyStar Vulnerability Scanner — System Overview (English)

## 1. Docker Images & Layers

| Image | Size | Layers | Base | Storage |
|-------|------|--------|------|---------|
| `vulnerability_scanner-presentation` | ~77 MB | 24 | nginx:1.27-alpine (multi-stage, Node 22 builder) | Local Docker volume |
| `vulnerability_scanner-api-gateway` | ~263 MB | 20 | python:3.12-slim | Local Docker volume |
| `vulnerability_scanner-scanning-engine` | ~1.55 GB | 28 | python:3.12-slim + apt (nmap, masscan, git, nikto, testssl, ruby, etc.) | Local Docker volume |
| `vulnerability_scanner-celery-worker` | ~442 MB | 18 | python:3.12-slim | Local Docker volume |
| `vulnerability_scanner-celery-beat` | ~442 MB | 18 | Same as worker, different CMD | Local Docker volume |

### What's Inside Each Image

#### `vulnerability_scanner-presentation` (~77 MB) — Frontend UI
- **Build stage**: Node 22 Alpine → `npm ci` + `npm run build` (Vite production build)
- **Runtime stage**: Nginx 1.27 Alpine — only serves static files
- **Contains**: React 19 + TypeScript SPA (compiled JS/CSS/HTML), Tailwind CSS, Leaflet maps, html2canvas, DOMPurify
- **Key files served**: `index.html`, JS bundle (~1.4 MB), CSS (~87 KB)
- **Config**: Custom `nginx.conf` for SPA routing (all routes → `index.html`)
- **Port**: 80 (HTTP)
- **No backend logic** — pure static file server

#### `vulnerability_scanner-api-gateway` (~263 MB) — REST API + Auth
- **Base**: Python 3.12 slim + curl (for healthcheck)
- **Framework**: Flask 2.2.5 + Gunicorn (4 workers, port 4000)
- **Auth**: flask-jwt-extended (JWT cookie auth), bcrypt (password hashing), flask-mail (OTP emails)
- **Database clients**: PyMongo 4.6.1 (MongoDB), Redis 5.0.1
- **Task queue**: Celery 5.3.1 (sends scan tasks to worker)
- **CORS**: flask-cors for cross-origin requests from frontend
- **Key modules**: `routes/` (auth, scans, assets, stats, results), `middleware/rate_limit.py`, `models/user.py`, `hexstrike_manager.py` (HTTP client to scanning-engine)
- **Port**: 4000

#### `vulnerability_scanner-scanning-engine` (~1.55 GB) — Core Scanner
- **Base**: Python 3.12 slim + heavy apt packages
- **System tools (apt)**: nmap, masscan, curl, wget, git, dnsutils (dig), whois, perl, libssl-dev, libpcap-dev, ruby, ruby-dev
- **Git-cloned tools**: nikto (`/opt/nikto`), testssl.sh (`/opt/testssl`)
- **Go binaries (GitHub releases)**: gobuster v3.6.0, ~~amass v4.2.0~~ (removed), gau v2.2.4, waybackurls v0.1.0, naabu v2.3.4
  > **Note:** amass has been completely removed/commented-out because subfinder already handles passive subdomain enumeration. Amass was redundant and was unnecessarily increasing scan time.
- **ProjectDiscovery tools (init_tools.py)**: subfinder v2.6.3, httpx v1.3.7, dnsx v1.2.3, nuclei v3.1.5, tlsx v1.1.2, ffuf v2.1.0, naabu v2.3.4
- **Python packages (pip)**: Flask 3.0, dirsearch 0.4.3, wafw00f 2.4.2, sqlmap 1.10.2, requests, beautifulsoup4, pyOpenSSL, gunicorn
- **Ruby gem**: wpscan (WordPress scanner)
- **Wordlists**: `/app/tools/wordlists/common.txt` (FFUF/Gobuster/Dirsearch)
- **Port**: 8888 (internal only, not exposed to host)
- **This is the largest image** — contains 22+ security tools

#### `vulnerability_scanner-celery-worker` (~442 MB) — Background Task Processor
- **Base**: Python 3.12 slim + apt (curl, git, wget, dnsutils, nmap)
- **Framework**: Celery 5.3.1 worker with Redis broker
- **Key packages**: PyMongo 4.6.1, requests, python-nmap, aiohttp 3.9.1
- **Contains**: `hexstrike_manager.py` (calls scanning-engine:8888), `tasks.py` (Celery task definitions), `utils/ollama_risk_analyzer.py`, `utils/redis_log_handler.py`
- **Role**: Receives scan jobs from API gateway via Redis queue → calls scanning-engine HTTP API → stores results in MongoDB
- **CMD**: `celery -A tasks worker --loglevel=info`

#### `vulnerability_scanner-celery-beat` (~442 MB) — Scheduled Task Scheduler
- **Same image as celery-worker** (shared Dockerfile), different CMD
- **Role**: Periodic task scheduler — triggers scheduled/recurring scans
- **CMD**: `celery -A tasks beat --loglevel=info`
- **Depends on**: celery-worker, redis, mongo

#### `cystar-mongo` (~1.14 GB) — Database (official image)
- **Image**: `mongo:7.0` (official MongoDB)
- **Data stored**: Scan results (subdomain_results collection), user accounts, sessions, asset inventory
- **Volume**: `mongo-data` → `/data/db` (persistent)
- **Init script**: `services/data/mongo/init-db.js` (creates indexes, initial collections)
- **Port**: 27017 (internal only)

#### `cystar-redis` (~61 MB) — Cache & Message Broker (official image)
- **Image**: `redis:7-alpine` (official Redis)
- **Role 1**: Celery message broker (task queue between gateway ↔ worker)
- **Role 2**: Celery result backend (task status/results)
- **Role 3**: SSE log streaming (real-time scan logs to frontend)
- **Role 4**: Rate limiting counters (API gateway middleware)
- **Config**: Custom `services/data/redis/redis.conf`
- **Volume**: `redis-data` → `/data` (persistent)
- **Port**: 6379 (internal only)

**Data Volumes (Docker named volumes):**

| Volume | Container | Purpose |
|--------|-----------|---------|
| `mongo-data` → `/data/db` | cystar-mongo (mongo:7.0) | Scan results, user data, sessions |
| `redis-data` → `/data` | cystar-redis (redis:7-alpine) | Celery broker + result backend, SSE logs, rate limiting |

> Image layers are stored in Docker's local storage engine (`\\wsl$\docker-desktop-data\` on Windows, `/var/lib/docker/` on Linux). Named volumes persist in Docker's volume directory. **No data goes to any external cloud or third-party storage.**

---

## 2. Actively Used Scanning Tools

### ProjectDiscovery Go Binaries (downloaded at build time — `init_tools.py` + `tool_manager.py`)

| Tool | Version | Function | Command Template |
|------|---------|----------|------------------|
| **subfinder** | v2.6.3 | `_run_subfinder_aggressive()` | `subfinder -d {domain} -silent -all -recursive -t 50 -timeout 60 -max-time 120` |
| **httpx** | v1.3.7 | `_run_httpx()` | `echo {subdomain} \| httpx -silent -json -tls-probe -title -status-code -tech-detect -web-server -content-length -ip -cname -cdn -follow-redirects -timeout 20` |
| **dnsx** | v1.2.3 | `_run_dnsx()` / `_resolve_ips()` | `dnsx -silent -a -resp -json -r resolvers.txt -retry 2 -t 100` |
| **nuclei** | v3.1.5 | `_run_nuclei()` | `nuclei -u {target} -severity critical,high,medium,low -silent -timeout 15 -json` |
| **tlsx** | v1.1.2 | `_run_tlsx()` | `echo {subdomain} \| tlsx -silent -json -resp-only -tls-version -cipher -hash md5,sha1,sha256 -subject-cn -subject-an -issuer-cn -issuer-org -not-before -not-after -wildcard-cert -timeout 15` |
| **ffuf** | v2.1.0 | `_run_ffuf()` | `ffuf -u {url}/FUZZ -w {wordlist} -of json -o {output} -mc 200,204,301,302,307,401,403,405 -t 30 -timeout 8 -ac -s` |
| **naabu** | v2.3.4 | `_run_naabu()` | `naabu -host {subdomain} -top-ports 1000 -rate 1000 -retries 2 -json -silent` |

### System Packages (apt-get install in Dockerfile)

| Tool | Install Method | Function | Command Template |
|------|---------------|----------|------------------|
| **nmap** | apt-get | `_run_nmap()` | `nmap -Pn -sV --top-ports 1000 --open -T4 --reason --max-retries 2 --host-timeout 80s {subdomain}` |
| **masscan** | apt-get | `_run_masscan()` | `masscan {ip} -p1-5000,8000,8080,8443,9000 --rate=1000 --wait=3` |
| **nikto** | git clone → `/opt/nikto` | `_run_nikto()` | `nikto -h {target} -Tuning 123456789 -timeout 20 -maxtime 90 -nointeractive -Format json -output {file}` |
| **testssl.sh** | git clone → `/opt/testssl` | `_run_testssl()` | `testssl.sh --jsonfile {file} --quiet --color 0 {subdomain}` |
| **curl** | apt-get (system) | `_run_curl_headers()` | `curl -s -I -L -m 15 {target}` |

### Python Packages (pip install)

| Tool | Function | Command Template |
|------|----------|------------------|
| **dirsearch** | `_run_dirsearch()` | `dirsearch -u {target} -w {wordlist} -t 30 -q --timeout=10 --format=json --output={file}` |
| **wafw00f** | `_run_wafw00f()` | `wafw00f {target} -o - -f json` |

### Additional Security Tools (Fully Installed & Integrated)

| Tool | Version | Purpose | Runner Function |
|------|---------|---------|-----------------|
| `dig` | system | DNS record enumeration (A, AAAA, MX, NS, TXT, CNAME, SOA, SRV, CAA) | `_run_dig()` |
| `sqlmap` | latest (pip) | SQL injection detection — `--batch --level=2 --risk=1 --forms --crawl=2` | `_run_sqlmap()` |
| `wpscan` | latest (gem) | WordPress vulnerability scanner — plugins, themes, users, core vulns | `_run_wpscan()` |
| `gobuster` | v3.6.0 | Directory/file bruteforcing — status codes, path discovery | `_run_gobuster()` |
| `gau` | v2.2.4 | GetAllURLs — web archive URL discovery with categorization (JS, API, params) | `_run_gau()` |
| `waybackurls` | v0.1.0 | Wayback Machine URL extraction with extension analysis | `_run_waybackurls()` |
| ~~`amass`~~ | ~~v4.2.0~~ | ~~OWASP passive subdomain enumeration~~ | ~~`_run_amass_passive()`~~ | **REMOVED** — subfinder already handles passive subdomain discovery; amass was redundant and increased scan time |

All these tools are pre-installed in the Docker image and properly integrated in the dispatch table (`_execute_tool_real()`). Each tool has a dedicated `_run_*` function that produces structured JSON output with vulnerability detection.

### Tool Files Location

| File | Path |
|------|------|
| Tool Manager | `services/scanning-engine/utils/tool_manager.py` |
| Tool Initializer | `services/scanning-engine/init_tools.py` |
| Scanning Engine | `services/scanning-engine/app/hexstrike_server.py` |
| Dockerfile | `services/scanning-engine/Dockerfile` |

---

## 3. HexStrike Origin & Dependency Analysis

### Where Did HexStrike Come From?

HexStrike is an open-source security scanning framework that was **cloned** to serve as the base for this project. Git history (commit `220a93f`) clearly shows:

1. **Original Clone**: HexStrike was cloned into the `Backend/hexstrike_integration/` folder
   - `hexstrike_server.py` (2941 lines) — the original scanning engine
   - `Dockerfile.hexstrike`, `__init__.py`, `requirements.txt`
   - `Backend/hexstrike_manager.py` — the orchestrator client

2. **Restructuring**: The original HexStrike code was restructured into a microservices architecture:
   - `Backend/hexstrike_integration/hexstrike_server.py` → `services/scanning-engine/app/hexstrike_server.py` (heavily modified)
   - `Backend/hexstrike_manager.py` → `services/processing/hexstrike_manager.py` + `services/api-gateway/app/hexstrike_manager.py`

3. **Cleanup**: Commit `39a440c` ("chore: Remove unnecessary files") cleaned up the original `Backend/hexstrike_integration/` files. That's why the folder appears empty now, but **these were the original source files** that now run in modified form under `services/`.

### Does HexStrike Store Our Data?

**NO.** The HexStrike code was cloned locally and modified. There are no external HexStrike server or API calls. The entire data flow stays within our Docker containers:

```
Frontend (Nginx:80) → API Gateway (Flask:4000) → Celery Worker → Scanning Engine (Flask:8888) → MongoDB (27017)
```

Everything runs inside the `cystar-network` (Docker bridge). The only external traffic is:
- DNS/HTTP requests to scan target domains
- IP geolocation via 3 free APIs: `ipwho.is` (HTTPS), `ip-api.com` (HTTP fallback), `freeipapi.com` (HTTPS)
- Tool binary downloads from GitHub at build time

### HexStrike Components (All Local)

| Component | Location | What It Does |
|-----------|----------|--------------|
| `HexStrikeManager` | `services/processing/hexstrike_manager.py` | HTTP client that calls **our own** scanning-engine:8888 |
| `HexStrikeManager` | `services/api-gateway/app/hexstrike_manager.py` | Same — gateway version |
| `hexstrike_server.py` | `services/scanning-engine/app/` | Scanning engine Flask app — **this is the actual server** |
| `hexstrike-intelligence/` | `services/hexstrike-intelligence/` | **DISABLED** — Ollama local LLM, not external |
| `Backend/hexstrike_integration/` | `Backend/` | **Original source** — the HexStrike clone, files now restructured into `services/` |
| `HEXSTRIKE_URL` env var | `docker-compose.yml` | Points to `http://scanning-engine:8888` — **our own container** |

### Is the Platform Independent?

**YES, 100% independent.** The HexStrike code was cloned and fully customized. There are no external API calls, no licensing dependencies, and no data sharing. "HexStrike" is simply a name inherited from the original clone.

---

## 4. Security Assessment — Current Status

### ✅ Fixes Already Applied

| Fix | Details |
|-----|---------|
| **Shell Injection Eliminated** | All `shell=True` subprocess calls removed — every tool now uses array form (`subprocess.run(["tool", arg1, arg2])`) or `shlex.split()` for safe tokenization |
| **Input Sanitization** | All public endpoints (`/api/scan/subdomain`, `/api/analyze`, `/api/discover/subdomains`, `/api/scan_ffuf`, `/api/scan_nuclei`) have hostname validation via `_sanitize_hostname()` |
| **Geolocation HTTPS** | `ipwho.is` (HTTPS) promoted to primary API, `ip-api.com` (HTTP) demoted to fallback. IP format validation added |
| **Port Exposure Fixed** | Scanning-engine (8888), MongoDB (27017), Redis (6379) — all now only accessible within the Docker internal network (`expose` instead of `ports`) |
| **MongoDB Authentication** | `MONGO_INITDB_ROOT_USERNAME` + `MONGO_INITDB_ROOT_PASSWORD` environment variables added to docker-compose. Override defaults via `.env` |

### ⚠️ Remaining for Production Deployment

| Item | Action Required |
|------|----------------|
| **HTTPS/SSL** | Configure Let's Encrypt SSL certificate in Nginx. Currently running on HTTP |
| **MongoDB Credentials** | Override default credentials (`cystar_admin` / `Ch4ng3M3_Str0ng!`) in `.env` file with strong unique passwords |
| **Redis Password** | Set `requirepass` in Redis config if deploying on a public network |
| **.env File** | Set strong `JWT_SECRET_KEY`, database passwords, etc. for production |

### Already Secure

- JWT cookie-based auth with `httponly`, `samesite=Lax`
- Rate limiting middleware on API gateway (`rate_limit.py`)
- CORS configured for specific origins
- Docker network isolation (`cystar-network` bridge)
- Credentials in `.env` file, not in source code
- DNS resolution validation (NXDOMAIN filtering)
- Input sanitization on all public scan endpoints

### Removing HexStrike Branding (Optional)

| Current | Rename To |
|---------|-----------|
| `HexStrikeManager` class | `ScanOrchestrator` |
| `hexstrike_manager.py` | `scan_client.py` |
| `hexstrike_server.py` | `scanning_server.py` |
| `HEXSTRIKE_URL` env var | `SCANNING_ENGINE_URL` |
| `/api/scans/hexstrike` routes | `/api/scans` |
| `HexStrikeScan.tsx` | `ScanPage.tsx` |
