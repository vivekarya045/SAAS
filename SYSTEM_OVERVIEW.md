# CyStar Vulnerability Scanner — System Overview (Hinglish)

## 1. Docker Images & Layers

| Image | Registry Image | Size | Layers | Base | Storage |
|-------|----------------|------|--------|------|---------|
| `vulnerability_scanner-presentation` | `ghcr.io/omjee73/cystar-frontend` | ~77 MB | 24 | nginx:1.27-alpine (multi-stage, Node 22 builder) | Local + ghcr.io |
| `vulnerability_scanner-api-gateway` | `ghcr.io/omjee73/cystar-api-gateway` | ~263 MB | 20 | python:3.12-slim | Local + ghcr.io |
| `vulnerability_scanner-scanning-engine` | `ghcr.io/omjee73/cystar-scanning-engine` | ~1.55 GB | 28 | python:3.12-slim + apt (nmap, masscan, git, nikto, testssl, ruby, etc.) | Local + ghcr.io |
| `vulnerability_scanner-celery-worker` | `ghcr.io/omjee73/cystar-processing` | ~442 MB | 18 | python:3.12-slim | Local + ghcr.io |
| `vulnerability_scanner-celery-beat` | `ghcr.io/omjee73/cystar-processing` | ~442 MB | 18 | Same as worker, different CMD | Local + ghcr.io |

### Har Image Ke Andar Kya Hai

#### `vulnerability_scanner-presentation` (~77 MB) — Frontend UI
- **Build stage**: Node 22 Alpine → `npm ci` + `npm run build` (Vite production build)
- **Runtime stage**: Nginx 1.27 Alpine — sirf static files serve karta hai
- **Contains**: React 19 + TypeScript SPA (compiled JS/CSS/HTML), Tailwind CSS, Leaflet maps, html2canvas, DOMPurify
- **Key files served**: `index.html`, JS bundle (~1.4 MB), CSS (~87 KB)
- **Config**: Custom `nginx.conf` SPA routing ke liye (saare routes → `index.html`)
- **Port**: 80 (HTTP)
- **Koi backend logic nahi** — pure static file server hai

#### `vulnerability_scanner-api-gateway` (~263 MB) — REST API + Auth
- **Base**: Python 3.12 slim + curl (healthcheck ke liye)
- **Framework**: Flask 2.2.5 + Gunicorn (4 workers, port 4000)
- **Auth**: flask-jwt-extended (JWT cookie auth), bcrypt (password hashing), flask-mail (OTP emails)
- **Database clients**: PyMongo 4.6.1 (MongoDB), Redis 5.0.1
- **Task queue**: Celery 5.3.1 (scan tasks worker ko bhejta hai)
- **CORS**: flask-cors frontend se cross-origin requests ke liye
- **Key modules**: `routes/` (auth, scans, assets, stats, results), `middleware/rate_limit.py`, `models/user.py`, `hexstrike_manager.py` (scanning-engine ka HTTP client)
- **Port**: 4000

#### `vulnerability_scanner-scanning-engine` (~1.55 GB) — Core Scanner
- **Base**: Python 3.12 slim + heavy apt packages
- **System tools (apt)**: nmap, masscan, curl, wget, git, dnsutils (dig), whois, perl, libssl-dev, libpcap-dev, ruby, ruby-dev
- **Git-cloned tools**: nikto (`/opt/nikto`), testssl.sh (`/opt/testssl`)
- **Go binaries (GitHub releases)**: gobuster v3.6.0, ~~amass v4.2.0~~ (removed), gau v2.2.4, waybackurls v0.1.0, naabu v2.3.4
  > **Note:** amass ko completely remove/comment-out kar diya gaya hai kyunki subfinder already passive subdomain enumeration handle kar raha hai. Amass redundant tha aur scan time unnecessarily badha raha tha.
- **ProjectDiscovery tools (init_tools.py)**: subfinder v2.6.3, httpx v1.3.7, dnsx v1.2.3, nuclei v3.1.5, tlsx v1.1.2, ffuf v2.1.0, naabu v2.3.4
- **Python packages (pip)**: Flask 3.0, dirsearch 0.4.3, wafw00f 2.4.2, sqlmap 1.10.2, requests, beautifulsoup4, pyOpenSSL, gunicorn
- **Ruby gem**: wpscan (WordPress scanner)
- **Wordlists**: `/app/tools/wordlists/common.txt` (FFUF/Gobuster/Dirsearch ke liye)
- **Port**: 8888 (sirf internal, host pe expose nahi)
- **Yeh sabse badi image hai** — 22+ security tools hai isme

#### `vulnerability_scanner-celery-worker` (~442 MB) — Background Task Processor
- **Base**: Python 3.12 slim + apt (curl, git, wget, dnsutils, nmap)
- **Framework**: Celery 5.3.1 worker Redis broker ke saath
- **Key packages**: PyMongo 4.6.1, requests, python-nmap, aiohttp 3.9.1
- **Contains**: `hexstrike_manager.py` (scanning-engine:8888 ko call karta hai), `tasks.py` (Celery task definitions), `utils/ollama_risk_analyzer.py`, `utils/redis_log_handler.py`
- **Role**: API gateway se Redis queue ke through scan jobs receive karta hai → scanning-engine HTTP API call karta hai → results MongoDB me store karta hai
- **CMD**: `celery -A tasks worker --loglevel=info`

#### `vulnerability_scanner-celery-beat` (~442 MB) — Scheduled Task Scheduler
- **Same image as celery-worker** (shared Dockerfile), different CMD
- **Role**: Periodic task scheduler — scheduled/recurring scans trigger karta hai
- **CMD**: `celery -A tasks beat --loglevel=info`
- **Depends on**: celery-worker, redis, mongo

#### `cystar-mongo` (~1.14 GB) — Database (official image)
- **Image**: `mongo:7.0` (official MongoDB)
- **Data stored**: Scan results (subdomain_results collection), user accounts, sessions, asset inventory
- **Volume**: `mongo-data` → `/data/db` (persistent)
- **Init script**: `services/data/mongo/init-db.js` (indexes aur initial collections banata hai)
- **Port**: 27017 (sirf internal)

#### `cystar-redis` (~61 MB) — Cache & Message Broker (official image)
- **Image**: `redis:7-alpine` (official Redis)
- **Role 1**: Celery message broker (task queue — gateway ↔ worker ke beech)
- **Role 2**: Celery result backend (task status/results)
- **Role 3**: SSE log streaming (real-time scan logs frontend ko)
- **Role 4**: Rate limiting counters (API gateway middleware)
- **Config**: Custom `services/data/redis/redis.conf`
- **Volume**: `redis-data` → `/data` (persistent)
- **Port**: 6379 (sirf internal)

**Data Volumes (Docker named volumes):**

| Volume | Container | Purpose |
|--------|-----------|---------|
| `mongo-data` → `/data/db` | cystar-mongo (mongo:7.0) | Scan results, user data, sessions |
| `redis-data` → `/data` | cystar-redis (redis:7-alpine) | Celery broker + result backend, SSE logs, rate limiting |

> Image layers Docker ke local storage engine me store hote hai (`\\wsl$\docker-desktop-data\` Windows pe, `/var/lib/docker/` Linux pe). Named volumes Docker ke volume directory me persist karte hai. **Saari images GitHub Container Registry (`ghcr.io/omjee73/`) pe bhi published hai.** Pull karne ke liye: `docker compose pull`. Registry manage karne ke liye `registry-push.ps1` script use karo.

---

## 2. Actively Used Scanning Tools

### ProjectDiscovery Go Binaries (build time pe download — `init_tools.py` + `tool_manager.py`)

| Tool | Version | Function | Command Template |
|------|---------|----------|------------------|
| **subfinder** | v2.6.3 | `_run_subfinder_aggressive()` | `subfinder -d {domain} -silent -all -recursive -t 50 -timeout 60 -max-time 120` |
| **httpx** | v1.3.7 | `_run_httpx()` | `echo {subdomain} \| httpx -silent -json -tls-probe -title -status-code -tech-detect -web-server -content-length -ip -cname -cdn -follow-redirects -timeout 20` |
| **dnsx** | v1.2.3 | `_run_dnsx()` / `_resolve_ips()` | `dnsx -silent -a -resp -json -r resolvers.txt -retry 2 -t 100` |
| **nuclei** | v3.1.5 | `_run_nuclei()` | `nuclei -u {target} -severity critical,high,medium,low -silent -timeout 15 -json` |
| **tlsx** | v1.1.2 | `_run_tlsx()` | `echo {subdomain} \| tlsx -silent -json -resp-only -tls-version -cipher -hash md5,sha1,sha256 -subject-cn -subject-an -issuer-cn -issuer-org -not-before -not-after -wildcard-cert -timeout 15` |
| **ffuf** | v2.1.0 | `_run_ffuf()` | `ffuf -u {url}/FUZZ -w {wordlist} -of json -o {output} -mc 200,204,301,302,307,401,403,405 -t 30 -timeout 8 -ac -s` |
| **naabu** | v2.3.4 | `_run_naabu()` | `naabu -host {subdomain} -top-ports 1000 -rate 1000 -retries 2 -json -silent` |

### System Packages (Dockerfile me apt-get install)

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
| ~~`amass`~~ | ~~v4.2.0~~ | ~~OWASP passive subdomain enumeration~~ | ~~`_run_amass_passive()`~~ | **REMOVED** — subfinder already passive subdomain discovery handle karta hai, amass redundant tha aur scan time badha raha tha |

Ye saare tools Docker image me pre-installed hai aur dispatch table (`_execute_tool_real()`) me properly integrated hai. Har tool ka apna dedicated `_run_*` function hai jo structured JSON output deta hai with vulnerability detection.

### Tool Files Location

| File | Path |
|------|------|
| Tool Manager | `services/scanning-engine/utils/tool_manager.py` |
| Tool Initializer | `services/scanning-engine/init_tools.py` |
| Scanning Engine | `services/scanning-engine/app/hexstrike_server.py` |
| Dockerfile | `services/scanning-engine/Dockerfile` |

---

## 3. HexStrike Origin & Dependency Analysis

### HexStrike Kahan Se Aaya?

HexStrike ek open-source security scanning framework hai jise **clone karke** is project ka base banaya gaya. Git history (commit `220a93f`) me clearly dikhta hai:

1. **Original Clone**: `Backend/hexstrike_integration/` folder me HexStrike clone kiya gaya tha
   - `hexstrike_server.py` (2941 lines) — original scanning engine
   - `Dockerfile.hexstrike`, `__init__.py`, `requirements.txt`
   - `Backend/hexstrike_manager.py` — orchestrator client

2. **Restructuring**: Original HexStrike code ko microservices architecture me restructure kiya gaya:
   - `Backend/hexstrike_integration/hexstrike_server.py` → `services/scanning-engine/app/hexstrike_server.py` (heavily modified)
   - `Backend/hexstrike_manager.py` → `services/processing/hexstrike_manager.py` + `services/api-gateway/app/hexstrike_manager.py`

3. **Cleanup**: Commit `39a440c` ("chore: Remove unnecessary files") me original `Backend/hexstrike_integration/` files clean up kiye gaye. Isliye folder ab empty dikhta hai, lekin **ye hi source files thi** jo ab `services/` me modified form me chal rahi hai.

### Kya HexStrike Humara Data Store Kar Rha Hai?

**NAHI.** HexStrike ka code locally clone karke modify kiya gaya hai. Koi external HexStrike server ya API call nahi hota. Pura data flow apne Docker containers ke andar hai:

```
Frontend (Nginx:80) → API Gateway (Flask:4000) → Celery Worker → Scanning Engine (Flask:8888) → MongoDB (27017)
```

Sab kuch `cystar-network` (Docker bridge) ke andar hota hai. Bahar sirf ye jaata hai:
- Target domains ko scan karne ke liye DNS/HTTP requests
- IP geolocation ke liye 3 free APIs: `ipwho.is` (HTTPS), `ip-api.com` (HTTP fallback), `freeipapi.com` (HTTPS)
- Build time pe GitHub se tool binaries download

### HexStrike Components (Sab Local Hai)

| Component | Location | Kya Karta Hai |
|-----------|----------|---------------|
| `HexStrikeManager` | `services/processing/hexstrike_manager.py` | HTTP client jo **apne hi** scanning-engine:8888 ko call karta hai |
| `HexStrikeManager` | `services/api-gateway/app/hexstrike_manager.py` | Same — gateway version |
| `hexstrike_server.py` | `services/scanning-engine/app/` | Scanning engine Flask app — **ye hi actual server hai** |
| `hexstrike-intelligence/` | `services/hexstrike-intelligence/` | **DISABLED** — Ollama local LLM, external nahi |
| `Backend/hexstrike_integration/` | `Backend/` | **Original source** — HexStrike clone tha, ab files `services/` me restructure ho chuki hai |
| `HEXSTRIKE_URL` env var | `docker-compose.yml` | Points to `http://scanning-engine:8888` — **apna hi container** |

### Kya Platform Independent Hai?

**HAA, 100% independent hai.** HexStrike ka code clone karke apna bana liya hai. Koi external API call nahi, koi licensing dependency nahi, koi data sharing nahi. "HexStrike" bas ek naam hai jo original clone se aaya hai.

---

## 4. Security Assessment — Current Status

### ✅ Jo Fix Ho Chuka Hai

| Fix | Details |
|-----|---------|
| **Shell Injection Eliminated** | Sare `shell=True` subprocess calls hata diye — ab sab array form me hai (`subprocess.run(["tool", arg1, arg2])`) ya `shlex.split()` se safely tokenized hai |
| **Input Sanitization** | Sare public endpoints (`/api/scan/subdomain`, `/api/analyze`, `/api/discover/subdomains`, `/api/scan_ffuf`, `/api/scan_nuclei`) pe hostname validation hai — `_sanitize_hostname()` function se |
| **Geolocation HTTPS** | `ipwho.is` (HTTPS) ko primary API bana diya, `ip-api.com` (HTTP) ab fallback hai. IP format validation bhi add kiya |
| **Port Exposure Fixed** | Scanning-engine (8888), MongoDB (27017), Redis (6379) — sab ab sirf Docker internal network pe accessible hai (`expose` use kiya, `ports` hata diya) |
| **MongoDB Authentication** | `MONGO_INITDB_ROOT_USERNAME` + `MONGO_INITDB_ROOT_PASSWORD` environment variables add kiye docker-compose me. Default credentials `.env` se override karo |

### ⚠️ Production Deployment Ke Liye Remaining

| Item | Action Required |
|------|----------------|
| **HTTPS/SSL** | Nginx me Let's Encrypt SSL certificate configure karo. Abhi HTTP pe chal raha hai |
| **MongoDB Credentials** | Default credentials (`cystar_admin` / `Ch4ng3M3_Str0ng!`) ko `.env` file me override karo with strong unique passwords |
| **Redis Password** | Redis config me `requirepass` set karo agar public network pe deploy kar rahe ho |
| **.env File** | Production me strong `JWT_SECRET_KEY`, database passwords, etc. set karo |

### Jo Pehle Se Secure Hai

- JWT cookie-based auth with `httponly`, `samesite=Lax`
- Rate limiting middleware on API gateway (`rate_limit.py`)
- CORS configured for specific origins
- Docker network isolation (`cystar-network` bridge)
- Credentials `.env` file me, source code me nahi
- DNS resolution validation (NXDOMAIN filtering)
- Input sanitization on all public scan endpoints

### HexStrike Branding Hatane Ke Liye (Optional)

| Current | Rename To |
|---------|-----------|
| `HexStrikeManager` class | `ScanOrchestrator` |
| `hexstrike_manager.py` | `scan_client.py` |
| `hexstrike_server.py` | `scanning_server.py` |
| `HEXSTRIKE_URL` env var | `SCANNING_ENGINE_URL` |
| `/api/scans/hexstrike` routes | `/api/scans` |
| `HexStrikeScan.tsx` | `ScanPage.tsx` |
