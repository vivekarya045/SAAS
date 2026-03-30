# Cystar VM Deployment + Scan Testing Guide (Hinglish)

Yeh guide aapko step-by-step batati hai ki project ko VM par kaise le jana hai, run kaise karna hai, scan test kaise karna hai, aur common errors kaise fix karne hain.

## 0) VM Details (aapne diye hue)

- VM IP: 10.24.9.80
- Username: vapt4
- Password: SWT3ecW80

Security note: Password public chat mein aa gaya hai, deployment ke baad password rotate kar dena best practice hai.

## 1) Local machine se VM connect karna (Windows PowerShell)

### Option A: Direct SSH

```powershell
ssh vapt4@10.24.9.80
```

Agar first time prompt aaye:

```text
Are you sure you want to continue connecting (yes/no/[fingerprint])?
```

`yes` likho, phir password daalo.

### Option B: VS Code Remote-SSH (best for development)

1. VS Code extension install karo: Remote - SSH
2. Command Palette: Remote-SSH: Connect to Host
3. Host add karo: `vapt4@10.24.9.80`
4. Password enter karo.
5. VM ke andar project folder open karo.

## 2) Project VM par le jana

Agar repo Git par hai, toh Git clone easiest hai.

### Method 1: Git clone (recommended)

VM shell mein:

```bash
sudo apt update
sudo apt install -y git
git clone <YOUR_REPO_URL> Vulnerability_Scanner
cd Vulnerability_Scanner
```

### Method 2: Local folder copy via SCP (agar Git available nahi)

Local machine PowerShell se:

```powershell
scp -r C:\Users\gomje\Vulnerability_Scanner vapt4@10.24.9.80:~/
```

VM shell mein:

```bash
cd ~/Vulnerability_Scanner
```

## 3) VM prerequisites install karna

Ubuntu/Debian VM ke liye:

```bash
sudo apt update
sudo apt install -y ca-certificates curl gnupg lsb-release

# Docker install
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo $VERSION_CODENAME) stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Docker without sudo (optional)
sudo usermod -aG docker $USER
newgrp docker
```

Verify:

```bash
docker --version
docker compose version
```

## 4) Environment file setup

Project root pe `.env` banao:

```bash
cp .env.example .env
```

Minimum values verify karo:

- JWT_SECRET_KEY strong random value hona chahiye
- MONGO_URI already internal compose value pe set hai
- REDIS_URL / CELERY_BROKER_URL / CELERY_RESULT_BACKEND internal values pe hi rehne do
- HEXSTRIKE_URL should be `http://scanning-engine:8888`
- MAIL_USERNAME / MAIL_PASSWORD blank chhod sakte ho dev mode ke liye

Random JWT secret generate (example):

```bash
openssl rand -hex 32
```

## 5) Services start karna

Project root mein:

```bash
docker compose up -d --build
```

Status check:

```bash
docker compose ps
```

Expected important services:

- presentation (port 80)
- api-gateway (port 4000)
- celery-worker
- celery-beat
- scanning-engine
- mongo
- redis

## 6) Health checks (first validation)

VM ke andar:

```bash
curl -s http://localhost:4000/health
curl -s http://localhost:4000/api/hexstrike/health
```

Expected:

- API health should return healthy
- hexstrike health should return online

Agar browser access available hai:

- Frontend: http://10.24.9.80
- API direct: http://10.24.9.80:4000/health

## 7) First scan test (UI method)

1. Browser mein `http://10.24.9.80` open karo.
2. Register karo.
3. Agar mail creds set nahi hain, backend dev mode mein OTP bypass/auto-verify path use karega.
4. Login karo.
5. Scan page pe domain dalo (safe target use karo), example:
   - `scanme.nmap.org` (testing ke liye commonly used)
6. HexStrike scan start karo.
7. Live logs terminal section mein aayenge.
8. Scan complete hone par results view karo.

## 8) First scan test (API method with curl)

### Step 1: Register

```bash
curl -i -c cookies.txt -X POST http://localhost:4000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"testuser@example.com","password":"Test@12345"}'
```

### Step 2: Login (JWT cookie set hoga)

```bash
curl -i -c cookies.txt -b cookies.txt -X POST http://localhost:4000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"testuser@example.com","password":"Test@12345"}'
```

### Step 3: HexStrike scan create

```bash
curl -s -c cookies.txt -b cookies.txt -X POST http://localhost:4000/api/scans/hexstrike \
  -H "Content-Type: application/json" \
  -d '{"domain":"scanme.nmap.org","scan_type":"comprehensive"}'
```

Response mein `scan_id` note karo.

### Step 4: Scan status check

```bash
curl -s -b cookies.txt http://localhost:4000/api/scans/hexstrike/<scan_id>
```

### Step 5: Final results

```bash
curl -s -b cookies.txt http://localhost:4000/api/scans/hexstrike/<scan_id>/results
```

## 9) Logs dekhkar debugging karna

Real-time combined logs:

```bash
docker compose logs -f --tail=200
```

Service-wise logs:

```bash
docker compose logs -f --tail=200 api-gateway
docker compose logs -f --tail=200 scanning-engine
docker compose logs -f --tail=200 celery-worker
docker compose logs -f --tail=200 mongo
docker compose logs -f --tail=200 redis
```

## 10) Common errors + fixes (most likely)

### Error 1: Port already in use

Symptom:

```text
Bind for 0.0.0.0:80 failed: port is already allocated
```

Fix:

```bash
sudo ss -ltnp | grep ':80'
# conflicting service stop karo (nginx/apache etc)
sudo systemctl stop nginx || true
sudo systemctl stop apache2 || true
docker compose up -d
```

### Error 2: Docker permission denied

Symptom:

```text
permission denied while trying to connect to the Docker daemon socket
```

Fix:

```bash
sudo usermod -aG docker $USER
newgrp docker
```

### Error 3: API healthy nahi ho rahi

Symptom: `/health` fail ya container restarting.

Check + fix:

```bash
docker compose ps
docker compose logs --tail=200 api-gateway
```

Likely causes:

- `.env` missing
- Mongo/Redis unhealthy
- Typo in environment variable values

### Error 4: Scan queue ho rahi hai but execute nahi ho rahi

Symptom: status `queued` pe stuck.

Fix checks:

```bash
docker compose logs --tail=200 celery-worker
docker compose logs --tail=200 redis
docker compose logs --tail=200 scanning-engine
```

Possible reasons:

- Celery worker down
- Redis connectivity issue
- scanning-engine unhealthy

### Error 5: Tools not found (nuclei/subfinder/etc)

Symptom scanning-engine logs mein tool missing messages.

Fix:

- `scanning-engine` image properly rebuild karo:

```bash
docker compose build --no-cache scanning-engine
docker compose up -d scanning-engine
```

- Entry startup logs verify karo (nuclei template update step visible honi chahiye).

### Error 6: Slow scan / timeout

Cause:

- VM CPU/RAM kam
- Outbound DNS/Internet blocked

Fix:

- VM resources increase karo (recommended 4 vCPU, 8GB+ RAM for heavy scans)
- DNS access allow karo (1.1.1.1, 8.8.8.8)
- First test small target pe karo

### Error 7: Login/Register issues due to mail

Agar SMTP set nahi hai, system dev mode path follow karta hai.

Fix options:

- Dev testing: MAIL_USERNAME/PASSWORD blank rehne do
- Production: valid SMTP creds set karo

## 11) Daily VM workflow (practical)

### Start all services

```bash
cd ~/Vulnerability_Scanner
docker compose up -d
```

### Update code and redeploy

```bash
cd ~/Vulnerability_Scanner
git pull
docker compose up -d --build
```

### Stop all services

```bash
cd ~/Vulnerability_Scanner
docker compose down
```

### Full reset (careful: removes volumes/data)

```bash
cd ~/Vulnerability_Scanner
docker compose down -v
```

## 12) Production hardening quick checklist

- VM password rotate karo
- SSH key-based login enable karo, password login disable karo
- Firewall: only required ports open (80, optional 4000 restricted)
- `.env` secrets strong rakho
- Mongo/Redis host exposure avoid karo (compose already internal use karta hai)
- Reverse proxy pe TLS add karo (Nginx + certificate)

## 13) Quick success criteria

Aapka setup successful tab maana jayega jab:

1. `docker compose ps` mein sab major services `Up` ho.
2. `http://<VM_IP>/` frontend load ho.
3. `http://<VM_IP>:4000/health` healthy aaye.
4. UI ya API se scan create ho aur `queued -> running -> completed` flow dikhe.
5. `/results` endpoint par data return ho.

---

Agar chaho, next step mein main aapke liye ek ready-made shell script bhi bana sakta hoon jo VM par auto install + deploy + health-check kar de (single command setup).
