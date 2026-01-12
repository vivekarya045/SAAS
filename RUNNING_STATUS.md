# 🚀 Vulnerability Scanner Platform - Running Status

**Date:** January 12, 2026  
**Status:** ✅ RUNNING

---

## 📊 Service Status

| Service | Port | Status | URL |
|---------|------|--------|-----|
| **Frontend (React)** | 3000 | ✅ Running | http://localhost:3000 |
| **Backend API (Flask)** | 5000 | ✅ Running | http://localhost:5000 |
| **MongoDB** | 27017 | ✅ Running | mongodb://localhost:27017 |
| **Redis** | 6379 | ⚠️ Not in Docker Compose | Local only |

---

## 🎯 How to Access

### 1. **Frontend Dashboard**
```
URL: http://localhost:3000
```

**Features Available:**
- User Registration & Login
- Email Verification (OTP)
- Scan Dashboard
- Historical Analytics
- PDF Report Download
- Scan History

**First Steps:**
1. Open http://localhost:3000 in your browser
2. Click "Register"
3. Enter your email, username, and password
4. Check your email for verification OTP
5. Enter OTP to activate account
6. Login to dashboard

---

### 2. **Backend API**
```
Base URL: http://localhost:5000
```

**Available Endpoints:**
- `GET http://localhost:5000/` - Health check & HTML status page
- `POST http://localhost:5000/api/auth/register` - User registration
- `POST http://localhost:5000/api/auth/login` - User login
- `POST http://localhost:5000/api/scan/knockpy` - Start Knockpy scan
- `POST http://localhost:5000/api/scan/subfinder` - Start Subfinder scan
- `GET http://localhost:5000/api/scan/results/<scan_id>` - Get scan results

---

### 3. **MongoDB**
```
Connection String: mongodb://localhost:27017
Database: subdomain_scanner
```

**Access with MongoDB Compass:**
1. Download: https://www.mongodb.com/products/compass
2. Connect to: `mongodb://localhost:27017`
3. Browse collections:
   - `users` - User accounts
   - `scans` - Scan results
   - `subdomains` - Discovered subdomains

---

## 🔧 Running Services Details

### Docker Containers

```bash
# View all running containers
docker ps

# Container Information:
# - flask-backend: Backend API server
# - mongo-db: MongoDB database
# - react-frontend: Frontend application
```

### View Logs

```bash
# Backend logs
docker logs flask-backend -f

# Frontend logs
docker logs react-frontend -f

# MongoDB logs
docker logs mongo-db -f
```

---

## 💼 Common Tasks

### 1. Stop All Services
```bash
docker-compose down
```

### 2. Start Services Again
```bash
docker-compose up
```

### 3. Rebuild After Code Changes
```bash
docker-compose up --build
```

### 4. View Container Logs
```bash
docker-compose logs -f backend
docker-compose logs -f frontend
```

### 5. Access Container Shell
```bash
docker exec -it flask-backend bash
docker exec -it react-frontend sh
```

### 6. Reset Database
```bash
# Remove volumes (WARNING: Deletes all data)
docker-compose down -v

# Restart clean
docker-compose up
```

---

## 🔐 Configuration Files

### Environment Variables
- **Location:** `.env` (root directory)
- **Contains:** API keys, database URIs, SMTP settings
- **Status:** ✅ Configured

### Backend Configuration
- **Location:** `Backend/.env` (for local development)
- **Used for:** Local testing without Docker

### Docker Compose
- **Location:** `docker-compose.yml` (root directory)
- **Services:** Backend, Frontend, MongoDB
- **Status:** ✅ Running

---

## 🛠️ Available Tools

All security tools are integrated and ready to use:

✅ **Subdomain Discovery:**
- Subfinder
- Knockpy

✅ **Network Analysis:**
- Nmap
- DNSx
- Dig

✅ **Web Analysis:**
- HTTPx
- WhatWeb
- cURL

✅ **Vulnerability Scanning:**
- OWASP ZAP (optional, requires separate setup)
- Nikto
- testssl.sh
- WPScan

✅ **Directory Enumeration:**
- FFuF

✅ **AI Analysis:**
- Cohere API (configured)

---

## 📝 First Scan - Step by Step

### Using the Dashboard

1. **Login** to http://localhost:3000
2. **Navigate** to "New Scan" → "Knockpy Scan"
3. **Enter Target:** `example.com` or any domain
4. **Click** "Start Scan"
5. **Monitor** progress in real-time
6. **View Results** when complete
7. **Download** PDF report

### What Will Happen

The scanner will:
1. ✅ Discover subdomains using Knockpy
2. ✅ Resolve DNS records
3. ✅ Extract SSL certificates
4. ✅ Probe HTTP/HTTPS services
5. ✅ Fingerprint technologies (WhatWeb)
6. ✅ Scan ports with Nmap
7. ✅ (Optional) Test vulnerabilities with ZAP
8. ✅ Generate comprehensive report

---

## ⚠️ Important Notes

### 1. Authorization
- ✅ Only scan domains you **own or have permission to test**
- ✅ Always obtain **written authorization**
- ✅ Follow **responsible disclosure** practices

### 2. Rate Limiting
- ✅ Scans are rate-limited to prevent DoS
- ✅ Not all tools run simultaneously
- ✅ Large domain scans may take time

### 3. Email Notifications
- ✅ Configured to send via Gmail SMTP
- ✅ Requires valid Gmail app password in `.env`
- ✅ Verification OTP sent automatically

### 4. External APIs
- ✅ MXToolbox API key configured
- ✅ DNSDumpster API key configured
- ✅ Cohere API key configured
- ✅ All have rate limits

---

## 🐛 Troubleshooting

### Frontend Not Loading
```bash
# Check frontend container
docker logs react-frontend

# Restart frontend
docker restart react-frontend
```

### API Returns 500 Error
```bash
# Check backend logs
docker logs flask-backend

# Restart backend
docker restart flask-backend
```

### Cannot Connect to MongoDB
```bash
# Check MongoDB container
docker logs mongo-db

# Verify connection
docker exec mongo-db mongosh --eval "db.version()"
```

### Scans Not Starting
```bash
# Check if Celery worker is running
# (Celery might not be in Docker Compose)

# For local development, start Celery:
cd Backend
celery -A celery_worker.celery_app worker --loglevel=info --pool=solo
```

---

## 📊 Performance Tips

1. **First Scan:** May take 5-10 minutes for complete analysis
2. **Large Domains:** Thousands of subdomains will take longer
3. **Active Scanning:** With ZAP enabled, scans can be 30+ minutes
4. **Parallel Scans:** Multiple scans can run simultaneously
5. **Resource Usage:** Monitor Docker resource consumption

---

## 🔒 Security Reminders

1. **Never commit `.env`** - Already in .gitignore ✅
2. **Rotate API keys** - Recommended every 90 days
3. **Use VPN** - When scanning external targets
4. **Respect robots.txt** - Follow web standards
5. **Monitor Rate Limits** - Don't exceed API quotas
6. **Backup Data** - Regularly backup MongoDB

---

## 📞 Support Resources

- 📖 **README:** [README.md](../README.md)
- 🛠️ **Tools List:** [TOOLS_LIST.md](../TOOLS_LIST.md)
- 🔗 **GitHub:** https://github.com/Omjee73/Vulnerability_Scanner
- 📚 **Documentation:** See README for detailed setup

---

## ✨ Next Steps

1. ✅ Access frontend at http://localhost:3000
2. ✅ Create user account
3. ✅ Verify email with OTP
4. ✅ Login to dashboard
5. ✅ Start your first scan
6. ✅ Review results
7. ✅ Download PDF report
8. ✅ Explore analytics dashboard

---

**Platform Status:** 🟢 OPERATIONAL  
**Last Updated:** January 12, 2026

For detailed information, see [README.md](../README.md)
