# 🔍 Vulnerability Scanner

<div align="center">

**A comprehensive automated vulnerability scanner with AI-powered recursive investigation, subdomain enumeration, and vulnerability assessment**

[Features](#-key-features) • [Installation](#-quick-start) • [Configuration](#-configuration) • [Usage](#-usage) • [API Keys](#-api-keys-setup)

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/Node.js-16%2B-green.svg)](https://nodejs.org/)
[![Docker](https://img.shields.io/badge/Docker-Compatible-blue.svg)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## 📋 Table of Contents

- [Project Overview](#-project-overview)
- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Prerequisites](#-prerequisites)
- [Quick Start](#-quick-start)
  - [Method 1: Docker Deployment (Recommended)](#method-1-docker-deployment-recommended)
  - [Method 2: Manual Installation](#method-2-manual-installation)
- [API Keys Setup](#-api-keys-setup)
- [Configuration](#-configuration)
- [ZAP Setup](#-owasp-zap-setup)
- [Running the Application](#-running-the-application)
- [Features in Detail](#-features-in-detail)
- [AI-Powered Recursive Recon](#-ai-powered-recursive-recon)
- [Troubleshooting](#-troubleshooting)
- [Security Best Practices](#-security-best-practices)
- [Contributing](#-contributing)

---

---

## 🎯 Project Overview

This **Vulnerability Scanner** is a full-stack application designed for comprehensive security reconnaissance and vulnerability assessment. It combines multiple industry-standard security tools with AI-powered analysis to provide deep insights into your target's security posture.

The platform features:
- 🌐 **React + TypeScript Frontend** with modern UI/UX
- 🐍 **Python Flask Backend** with RESTful API
- 🔄 **Celery Task Queue** for asynchronous scanning
- 🗄️ **MongoDB** for data persistence
- 🤖 **AI-Powered Analysis** using Cohere API
- 📊 **Real-time Statistics Dashboard**
- 📄 **PDF Report Generation**
- 🔐 **User Authentication & Authorization**

> ⚠️ **LEGAL WARNING:** This tool is intended for **authorized security testing only**. Scanning targets without explicit permission is illegal and unethical. Always obtain proper authorization before conducting any security assessments.

---

## ✨ Key Features

### 🔎 Reconnaissance & Discovery
- ✅ **Subdomain Enumeration**
  - Knockpy integration for comprehensive subdomain discovery
  - Subfinder integration with multiple data sources
  - Certificate transparency log analysis
  - DNS record enumeration
  
- ✅ **Network Analysis**
  - Nmap port scanning with service detection
  - HTTPx for HTTP/HTTPS probing
  - DNSx for DNS enumeration
  - Banner grabbing and service fingerprinting

- ✅ **Technology Detection**
  - WhatWeb for CMS and technology identification
  - Wappalyzer integration
  - HTTP header analysis
  - SSL/TLS certificate inspection

- ✅ **Infrastructure Mapping**
  - IP geolocation and ASN tracking
  - DNS and mail server diagnostics via MXToolbox API
  - Certificate chain validation
  - WHOIS information gathering

### 🛡️ Vulnerability Assessment
- 🔒 **OWASP ZAP Integration**
  - Spider scan for comprehensive crawling
  - Active vulnerability scanning
  - Passive vulnerability detection
  - Custom scan policies
  
- ⚙️ **Automated Scanning**
  - Celery-based asynchronous task execution
  - Redis message broker for task queuing
  - Parallel scan execution
  - Scheduled periodic scans

- 🎯 **Security Testing**
  - Nikto web server scanner
  - Directory brute-forcing with FFuF
  - SSL/TLS security testing with testssl.sh
  - WordPress vulnerability scanning with WPScan

### 📊 Reporting & Analytics
- 📄 **Comprehensive PDF Reports**
  - Executive summary with risk ratings
  - Detailed findings with CVE references
  - Remediation recommendations
  - Evidence screenshots and proof-of-concept

- 📈 **Historical Analysis Dashboard**
  - Subdomain growth tracking over time
  - Service and port change detection
  - Technology stack evolution
  - Certificate lifecycle monitoring
  - Vulnerability trend analysis

- 🔔 **Email Notifications**
  - Scan completion alerts
  - Critical vulnerability notifications
  - Account verification
  - Password reset functionality

### 👥 User Management
- 🔐 **Authentication System**
  - JWT-based authentication
  - Email verification with OTP
  - Secure password hashing
  - Session management

- 📊 **Multi-tenant Support**
  - User-specific scan history
  - Role-based access control
  - Asset management per user
  - Private scan results

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Frontend (React)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐   │
│  │  Dashboard   │  │   Scan UI    │  │  Report Viewer     │   │
│  └──────────────┘  └──────────────┘  └────────────────────┘   │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST API
┌────────────────────────────┴────────────────────────────────────┐
│                      Backend (Flask)                            │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────────────┐   │
│  │  API Routes  │  │  Auth System │  │  PDF Generator     │   │
│  └──────┬───────┘  └──────────────┘  └────────────────────┘   │
│         │                                                        │
│  ┌──────┴───────────────────────────────────────────────────┐  │
│  │              Celery Task Queue                           │  │
│  │  ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐        │  │
│  │  │  Nmap  │  │Knockpy │  │  ZAP   │  │  FFuF  │  ...   │  │
│  │  └────────┘  └────────┘  └────────┘  └────────┘        │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────┬────────────────┬──────────────────┬────────────────┘
             │                │                  │
    ┌────────┴────────┐  ┌───┴─────┐  ┌────────┴─────────┐
    │   MongoDB       │  │  Redis  │  │  External APIs   │
    │  (Database)     │  │ (Broker)│  │  (Cohere, etc.)  │
    └─────────────────┘  └─────────┘  └──────────────────┘
```

---

---

## 🤖 AI-Powered Recursive Recon & Investigation

The AI-driven loop makes reconnaissance **iterative and focused** while maintaining safety controls:

```mermaid
graph LR
    A[Initial Recon] --> B[LLM Analysis]
    B --> C[Generate Commands]
    C --> D[Sandboxed Execution]
    D --> E[Results Analysis]
    E --> B
```

### How It Works

1. **📥 Initial Analysis**: Feed reconnaissance output (subdomains, open ports, headers, certificates, tech stack) into an LLM
2. **💡 Smart Suggestions**: LLM suggests next-step investigative commands (targeted HTTP probes, specific ZAP scans, banner grabs)
3. **🔐 Sandboxed Execution**: Execute suggested commands in a controlled, rate-limited environment
4. **🔄 Iterative Refinement**: Return results to LLM for analysis and refined recommendations
5. **♻️ Recursive Loop**: Each iteration becomes smarter and more focused based on previous findings

> 🔒 **Critical Safety Note:** Run the AI loop only in a tightly controlled sandbox with strict network egress controls, resource limits, and explicit scope/rate restrictions to prevent accidental or abusive scanning. Logging, human approval gates, and kill-switches are strongly recommended.

---

## 📦 Prerequisites

Before you begin, ensure you have the following installed on your system:

### Required Software

| Software | Minimum Version | Purpose | Installation Link |
|----------|----------------|---------|-------------------|
| **Python** | 3.9+ | Backend runtime | [Download Python](https://www.python.org/downloads/) |
| **Node.js** | 16+ | Frontend runtime | [Download Node.js](https://nodejs.org/) |
| **npm** | 8+ | Package manager | Comes with Node.js |
| **MongoDB** | 5.0+ | Database | [Download MongoDB](https://www.mongodb.com/try/download/community) |
| **Redis** | 6.0+ | Task queue broker | [Download Redis](https://redis.io/download) |
| **Docker** | 20+ | Container runtime (optional) | [Download Docker](https://www.docker.com/get-started) |
| **Git** | 2.30+ | Version control | [Download Git](https://git-scm.com/downloads) |

### Security Tools

These tools should be installed and accessible in your system PATH or specified in `TOOLS_DIR`:

| Tool | Purpose | Installation |
|------|---------|--------------|
| **Nmap** | Port scanning | `sudo apt install nmap` or [Download](https://nmap.org/download.html) |
| **Subfinder** | Subdomain enumeration | [GitHub](https://github.com/projectdiscovery/subfinder) |
| **HTTPx** | HTTP probing | [GitHub](https://github.com/projectdiscovery/httpx) |
| **DNSx** | DNS enumeration | [GitHub](https://github.com/projectdiscovery/dnsx) |
| **Knockpy** | DNS reconnaissance | `pip install knockpy` |
| **WhatWeb** | Technology detection | `sudo apt install whatweb` |
| **Nikto** | Web vulnerability scanner | `sudo apt install nikto` |
| **FFuF** | Fuzzing tool | [GitHub](https://github.com/ffuf/ffuf) |
| **testssl.sh** | SSL/TLS testing | [GitHub](https://github.com/drwetter/testssl.sh) |
| **WPScan** | WordPress scanner | [GitHub](https://github.com/wpscanteam/wpscan) |
| **OWASP ZAP** | Vulnerability scanner | See [ZAP Setup](#-owasp-zap-setup) below |

### API Keys Required

You'll need API keys from the following services:

1. **MXToolbox API** - DNS and mail server diagnostics
   - Sign up: https://mxtoolbox.com/api/
   - Free tier available

2. **DNSDumpster API** - DNS reconnaissance
   - Sign up: https://dnsdumpster.com/
   - API documentation available on site

3. **Cohere API** - AI-powered analysis
   - Sign up: https://cohere.ai/
   - Free trial available with generous limits

4. **SMTP Server** - Email notifications
   - Gmail App Password (recommended)
   - Or any SMTP provider

---

## 🚀 Quick Start

### Method 1: Docker Deployment (Recommended)

This is the easiest way to get started with all services pre-configured.

#### Step 1: Clone the Repository

```bash
git clone https://github.com/Omjee73/Vulnerability_Scanner.git
cd Vulnerability_Scanner
```

#### Step 2: Configure Environment Variables

Create a `.env` file in the root directory:

```bash
# Copy the example file
cp .envexample .env

# Edit with your preferred editor
nano .env  # or notepad .env on Windows
```

Fill in your configuration (see [Configuration](#-configuration) section for details).

#### Step 3: Start with Docker Compose

```bash
# Build and start all services
docker-compose up --build

# Or run in detached mode
docker-compose up -d
```

This will start:
- Frontend on `http://localhost:3000`
- Backend API on `http://localhost:5000`
- MongoDB on `localhost:27017`
- Redis on `localhost:6379`

#### Step 4: Access the Application

Open your browser and navigate to:
```
http://localhost:3000
```

Create an account and start scanning!

---

### Method 2: Manual Installation

For development or customization, you can install components individually.

#### Step 1: Clone the Repository

```bash
git clone https://github.com/Omjee73/Vulnerability_Scanner.git
cd Vulnerability_Scanner
```

#### Step 2: Backend Setup

```bash
# Navigate to Backend directory
cd Backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Create .env file
cp .envexample .env
# Edit .env with your configuration (see Configuration section)
```

#### Step 3: Frontend Setup

Open a new terminal:

```bash
# Navigate to Frontend directory
cd Frontend

# Install Node.js dependencies
npm install

# Create production build (optional)
npm run build

# Or start development server
npm run dev
```

#### Step 4: Start MongoDB

```bash
# On Linux/macOS:
sudo systemctl start mongod

# On Windows (if installed as service):
net start MongoDB

# Or using Docker:
docker run -d -p 27017:27017 --name mongodb mongo:latest
```

#### Step 5: Start Redis

```bash
# On Linux:
sudo systemctl start redis

# On macOS:
brew services start redis

# On Windows or using Docker:
docker run -d -p 6379:6379 --name redis redis:latest
```

#### Step 6: Start Backend Server

In your backend terminal (with virtual environment activated):

```bash
# Start Flask application
python main.py
```

The backend API will be available at `http://localhost:5000`

#### Step 7: Start Celery Workers

Open another terminal in the Backend directory:

```bash
# Activate virtual environment
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Start Celery worker for task processing
celery -A celery_worker.celery_app worker --loglevel=info --pool=solo

# Optional: Start Celery Beat for scheduled tasks (in another terminal)
celery -A celery_worker.celery_app beat --loglevel=info
```

> **Note for Windows Users:** Use `--pool=solo` flag with Celery worker on Windows as it doesn't support the default prefork pool.

#### Step 8: Access the Application

Open your browser and navigate to:
```
http://localhost:3000
```

---

---

## 🔑 API Keys Setup

### 1. MXToolbox API Key

**Purpose:** DNS and mail server diagnostics, checking email security configurations

**Steps to obtain:**
1. Visit https://mxtoolbox.com/api/
2. Click "Sign Up" or "Get API Key"
3. Choose a plan (Free tier available with 100 requests/month)
4. Complete registration
5. Navigate to API dashboard to get your API key
6. Copy the API key to your `.env` file

```env
MXTOOLBOX_API_KEY=your_mxtoolbox_api_key_here
```

---

### 2. DNSDumpster API Key

**Purpose:** Comprehensive DNS reconnaissance and subdomain discovery

**Steps to obtain:**
1. Visit https://dnsdumpster.com/
2. Create an account or sign in
3. Navigate to API settings
4. Generate a new API key
5. Copy to your `.env` file

```env
DNSDUMPSTER_API_KEY=your_dnsdumpster_api_key_here
```

---

### 3. Cohere API Key

**Purpose:** AI-powered vulnerability analysis, CVE lookup, and intelligent threat assessment

**Steps to obtain:**
1. Visit https://cohere.ai/
2. Click "Get Started" or "Sign Up"
3. Complete registration (can use Google/GitHub)
4. Navigate to Dashboard → API Keys
5. Click "Create API Key"
6. Name your key (e.g., "Vulnerability Scanner")
7. Copy the API key immediately (it won't be shown again)
8. Add to your `.env` file

```env
COHERE_API_KEY=your_cohere_api_key_here
```

**Free Tier Details:**
- 100 API calls per minute
- 1000 API calls per month
- Perfect for testing and small-scale scans

---

### 4. Email (SMTP) Configuration

**Purpose:** Send verification emails, scan completion notifications, and alerts

#### Option A: Gmail (Recommended for testing)

1. Enable 2-Factor Authentication on your Google account
2. Generate an App Password:
   - Go to https://myaccount.google.com/security
   - Click "2-Step Verification"
   - Scroll down to "App passwords"
   - Select "Mail" and your device
   - Click "Generate"
   - Copy the 16-character password

3. Add to `.env`:

```env
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_16_character_app_password
```

#### Option B: Other SMTP Providers

- **Outlook/Hotmail:** `smtp-mail.outlook.com:587`
- **Yahoo:** `smtp.mail.yahoo.com:587`
- **SendGrid:** `smtp.sendgrid.net:587`
- **Mailgun:** `smtp.mailgun.org:587`

---

### 5. OWASP ZAP API Key

**Purpose:** Enable programmatic control of ZAP vulnerability scanner

**Steps to configure:**
1. Start OWASP ZAP application
2. Go to Tools → Options → API
3. Either:
   - Check "Enable API" and note the auto-generated key
   - Or set a custom API key
4. Add to `.env`:

```env
ZAP_ENABLED=true
ZAP_ADDRESS=localhost  # or 'zap' for Docker
ZAP_PORT=8080
ZAP_API_KEY=your_zap_api_key_here
```

> **Note:** To disable ZAP scanning, set `ZAP_ENABLED=false` in your `.env` file

---

## ⚙️ Configuration

### Environment Variables

You need to configure environment variables in two locations:

#### 1. Root `.env` (for Docker deployment)

Location: `./env` (root of repository)

```bash
# ==========================================
# ROOT ENVIRONMENT FOR DOCKER-COMPOSE
# ==========================================

# Flask-Mail Configuration
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_app_password_here

# JWT Secret Key (generate a strong random string)
JWT_SECRET_KEY=your_super_secret_jwt_key_here_change_this

# MongoDB Connection (for Docker use 'mongo' as hostname)
MONGO_URI=mongodb://mongo:27017/subdomain_scanner

# Tools Directory (absolute path inside container)
TOOLS_DIR=/app/tools

# API Keys
MXTOOLBOX_API_KEY=your_mxtoolbox_api_key
DNSDUMPSTER_API_KEY=your_dnsdumpster_api_key
COHERE_API_KEY=your_cohere_api_key

# OWASP ZAP Configuration (optional)
ZAP_ENABLED=true
ZAP_ADDRESS=zap  # Docker service name
ZAP_PORT=8080
ZAP_API_KEY=your_zap_api_key
```

#### 2. Backend `.env` (for local development)

Location: `Backend/.env`

```bash
# ==========================================
# BACKEND LOCAL DEVELOPMENT ENVIRONMENT
# ==========================================

# Flask-Mail Configuration
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_app_password_here

# JWT Secret Key
JWT_SECRET_KEY=your_super_secret_jwt_key_here_change_this

# MongoDB Connection (local installation)
MONGO_URI=mongodb://localhost:27017/subdomain_scanner

# Tools Directory (absolute path on your system)
TOOLS_DIR=C:/path/to/your/tools  # Windows
# TOOLS_DIR=/usr/local/bin         # Linux/macOS

# API Keys
MXTOOLBOX_API_KEY=your_mxtoolbox_api_key
DNSDUMPSTER_API_KEY=your_dnsdumpster_api_key
COHERE_API_KEY=your_cohere_api_key

# OWASP ZAP Configuration
ZAP_ENABLED=true
ZAP_ADDRESS=localhost
ZAP_PORT=8080
ZAP_API_KEY=your_zap_api_key
```

### Configuration Variables Explained

| Variable | Description | Example | Required |
|----------|-------------|---------|----------|
| `MAIL_SERVER` | SMTP server hostname | `smtp.gmail.com` | Yes |
| `MAIL_PORT` | SMTP server port | `587` | Yes |
| `MAIL_USE_TLS` | Enable TLS encryption | `True` | Yes |
| `MAIL_USERNAME` | Email address for sending | `your_email@gmail.com` | Yes |
| `MAIL_PASSWORD` | Email password/app password | `abcd efgh ijkl mnop` | Yes |
| `JWT_SECRET_KEY` | Secret for JWT tokens | Random string (32+ chars) | Yes |
| `MONGO_URI` | MongoDB connection string | `mongodb://localhost:27017/db_name` | Yes |
| `TOOLS_DIR` | Path to security tools | `/usr/local/bin` or `C:/tools` | Yes |
| `MXTOOLBOX_API_KEY` | MXToolbox API key | `uuid-format-key` | Yes |
| `DNSDUMPSTER_API_KEY` | DNSDumpster API key | `hex-string` | Yes |
| `COHERE_API_KEY` | Cohere AI API key | `alphanumeric-key` | Yes |
| `ZAP_ENABLED` | Enable/disable ZAP scanning | `true` or `false` | No |
| `ZAP_ADDRESS` | ZAP proxy address | `localhost` or `zap` | If ZAP enabled |
| `ZAP_PORT` | ZAP proxy port | `8080` | If ZAP enabled |
| `ZAP_API_KEY` | ZAP API authentication key | `random-string` | If ZAP enabled |

### Generating Secure JWT Secret Key

Use one of these methods to generate a strong JWT secret:

```bash
# Python
python -c "import secrets; print(secrets.token_urlsafe(32))"

# OpenSSL
openssl rand -base64 32

# Node.js
node -e "console.log(require('crypto').randomBytes(32).toString('base64'))"
```

### Security Best Practices

1. **Never commit `.env` files** - They're already in `.gitignore`
2. **Use strong JWT secrets** - Minimum 32 characters, random
3. **Use app passwords** - For Gmail, generate app-specific passwords
4. **Rotate keys regularly** - Change API keys and secrets periodically
5. **Limit API key permissions** - Use least-privilege principle
6. **Use environment-specific configs** - Different keys for dev/prod

---

## 🛡️ OWASP ZAP Setup

OWASP ZAP (Zed Attack Proxy) is a powerful vulnerability scanner integrated into this platform.

### Installation Options

#### Option 1: Docker (Recommended)

Add ZAP service to your `docker-compose.yml`:

```yaml
services:
  zap:
    image: owasp/zap2docker-stable
    command: zap.sh -daemon -host 0.0.0.0 -port 8080 -config api.key=your_api_key
    ports:
      - "8080:8080"
    networks:
      - scanner-network
```

Then:
```bash
docker-compose up zap -d
```

#### Option 2: Manual Installation

**Windows:**
1. Download installer from https://www.zaproxy.org/download/
2. Run the installer
3. Add ZAP to system PATH
4. Launch ZAP: `zap.sh -daemon -host localhost -port 8080`

**Linux:**
```bash
# Using apt (Debian/Ubuntu)
sudo apt update
sudo apt install zaproxy

# Using snap
sudo snap install zaproxy --classic

# From source
wget https://github.com/zaproxy/zaproxy/releases/download/v2.14.0/ZAP_2.14.0_Linux.tar.gz
tar -xvf ZAP_2.14.0_Linux.tar.gz
cd ZAP_2.14.0
./zap.sh -daemon -host localhost -port 8080
```

**macOS:**
```bash
# Using Homebrew
brew install --cask owasp-zap

# Or download from website
# https://www.zaproxy.org/download/
```

### ZAP Configuration

#### Starting ZAP in Daemon Mode

For automated scanning, start ZAP in headless daemon mode:

```bash
# Windows
zap.bat -daemon -host localhost -port 8080 -config api.key=your_api_key

# Linux/macOS
zap.sh -daemon -host localhost -port 8080 -config api.key=your_api_key
```

#### Configuring ZAP API

1. **Launch ZAP GUI** (for initial setup)
   ```bash
   zap.sh  # or zap.bat on Windows
   ```

2. **Enable API:**
   - Go to `Tools` → `Options` → `API`
   - Check "Enable API"
   - Set API Key or use auto-generated one
   - Note: Save the key immediately!

3. **Configure Network Settings:**
   - Go to `Tools` → `Options` → `Local Proxies`
   - Ensure Address: `localhost` (or `0.0.0.0` for Docker)
   - Port: `8080` (default)

4. **Security Settings:**
   - Go to `Tools` → `Options` → `API`
   - Uncheck "Disable the API key" (keep it enabled for security)
   - Add permitted addresses if needed

#### ZAP Scan Policies

The scanner uses custom policies for different scan types:

- **Spider Scan:** Crawls target to map all pages
- **Active Scan:** Tests for vulnerabilities (can be intrusive)
- **Passive Scan:** Analyzes traffic without active probing

Configure scan intensity in ZAP:
```
Tools → Options → Active Scan → Policy
```

### Testing ZAP Connection

Verify ZAP is running and accessible:

```bash
# Using curl
curl "http://localhost:8080/JSON/core/view/version/?apikey=your_api_key"

# Using Python
python -c "import requests; print(requests.get('http://localhost:8080/JSON/core/view/version/?apikey=your_api_key').json())"
```

Expected response:
```json
{
  "version": "2.14.0"
}
```

### Troubleshooting ZAP

**Problem:** ZAP not starting
- **Solution:** Check if port 8080 is already in use
  ```bash
  # Windows
  netstat -ano | findstr :8080
  
  # Linux/macOS
  lsof -i :8080
  ```

**Problem:** API key errors
- **Solution:** Ensure API key in `.env` matches ZAP configuration
- Verify ZAP API is enabled in settings

**Problem:** Connection refused
- **Solution:** Check ZAP is running in daemon mode
- Verify firewall isn't blocking port 8080

**Problem:** Scans taking too long
- **Solution:** Adjust scan policy to "Low" intensity
- Reduce thread count in Active Scan settings
- Use smaller scope for testing

### Disabling ZAP

If you don't want to use ZAP scanning:

```bash
# In your .env file
ZAP_ENABLED=false
```

The scanner will skip all ZAP-related vulnerability assessments.

---

## 💻 Running the Application

### Using Docker (Production-Ready)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down

# Rebuild after code changes
docker-compose up --build
```

### Manual Execution (Development)

You need 5 terminal windows:

**Terminal 1 - MongoDB:**
```bash
mongod --dbpath=/path/to/data/db
# Or if running as service: sudo systemctl start mongod
```

**Terminal 2 - Redis:**
```bash
redis-server
# Or if running as service: sudo systemctl start redis
```

**Terminal 3 - Backend:**
```bash
cd Backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
python main.py
```

**Terminal 4 - Celery Worker:**
```bash
cd Backend
source venv/bin/activate
celery -A celery_worker.celery_app worker --loglevel=info --pool=solo
```

**Terminal 5 - Frontend:**
```bash
cd Frontend
npm run dev
```

**Optional - Celery Beat (for scheduled scans):**
```bash
cd Backend
source venv/bin/activate
celery -A celery_worker.celery_app beat --loglevel=info
```

**Optional - OWASP ZAP:**
```bash
zap.sh -daemon -host localhost -port 8080 -config api.key=your_api_key
```

### Access Points

- **Frontend:** http://localhost:3000
- **Backend API:** http://localhost:5000
- **MongoDB:** localhost:27017
- **Redis:** localhost:6379
- **ZAP Proxy:** localhost:8080

---

## 🎮 Features in Detail

### 1. User Authentication & Registration

**Registration Flow:**
1. Navigate to http://localhost:3000/register
2. Enter email, username, and password
3. Click "Register"
4. Check email for verification OTP
5. Enter OTP on verification page
6. Account activated!

**Login:**
1. Go to http://localhost:3000/login
2. Enter credentials
3. Access dashboard

**Password Reset:**
- Click "Forgot Password" on login page
- Enter email
- Check email for reset link
- Set new password

### 2. Subdomain Scanning

**Using Knockpy Scanner:**
1. Log in to dashboard
2. Click "New Scan" → "Knockpy Scan"
3. Enter target domain (e.g., `example.com`)
4. Click "Start Scan"
5. Monitor real-time progress
6. View results when complete

**Using Subfinder Scanner:**
1. Navigate to "Subfinder Scan"
2. Enter target domain
3. Configure scan options:
   - Passive only (fast, safe)
   - Include active enumeration (slower, more results)
   - Enable certificate transparency lookup
4. Start scan
5. Download results as JSON/PDF

**Scan Results Include:**
- All discovered subdomains
- IP addresses and geolocation
- HTTP status codes
- Open ports and services
- Technology stack
- SSL/TLS certificates
- DNS records
- Security headers
- Vulnerability findings (if ZAP enabled)

### 3. Vulnerability Assessment

**Automated ZAP Scanning:**
When ZAP is enabled, each subdomain automatically goes through:

1. **Spider Scan** - Crawls all pages and resources
2. **Passive Scan** - Analyzes traffic for vulnerabilities
3. **Active Scan** - Tests for security issues (optional)

**Results categorized by:**
- 🔴 Critical (CVSS 9.0-10.0)
- 🟠 High (CVSS 7.0-8.9)
- 🟡 Medium (CVSS 4.0-6.9)
- 🔵 Low (CVSS 0.1-3.9)
- ⚪ Informational

### 4. AI-Powered CVE Lookup

**Cohere Integration:**
- Automatic CVE analysis for discovered vulnerabilities
- Natural language explanations of security issues
- Remediation recommendations
- Risk assessment and prioritization
- Exploitability scoring

**Usage:**
1. Complete a vulnerability scan
2. Click on any vulnerability finding
3. View AI-generated analysis
4. Get remediation steps
5. Export findings to PDF

### 5. Statistics Dashboard

**Analytics Available:**

**Scan History:**
- Total scans performed
- Success/failure rate
- Average scan duration
- Most scanned domains

**Subdomain Trends:**
- Subdomain count over time
- New vs. existing subdomains
- Subdomain growth rate
- Geographic distribution

**Vulnerability Metrics:**
- Total vulnerabilities found
- Severity distribution
- Most common vulnerabilities
- Remediation progress tracking

**Service Analysis:**
- Open ports distribution
- Running services detected
- Technology stack analysis
- Certificate expiration tracking

**Access Dashboard:**
```
http://localhost:3000/dashboard/statistics
```

### 6. PDF Report Generation

**Generate Reports:**
1. Navigate to scan results
2. Click "Download PDF Report"
3. Report includes:
   - Executive Summary
   - Scan metadata (date, duration, target)
   - Subdomain inventory
   - Port and service details
   - Technology fingerprints
   - Vulnerability findings
   - CVE details with CVSS scores
   - Remediation recommendations
   - Appendices and references

**Report Customization:**
- Include/exclude sections
- Filter by severity
- Add custom notes
- Branding options

### 7. Real-Time Scan Monitoring

**Live Progress Tracking:**
- WebSocket-based updates
- Progress percentage
- Current task being executed
- Subdomains discovered count
- Vulnerabilities found count
- Estimated time remaining

**Monitor Active Scans:**
```
http://localhost:3000/dashboard/active-scans
```

### 8. Asset Management

**Organize Your Targets:**
- Create asset groups
- Tag domains by category
- Set scan schedules
- Configure scan preferences per asset
- Track asset ownership

**Asset Features:**
- Bulk import/export
- Custom metadata
- Scan history per asset
- Notification preferences
- Access control

### 9. Email Notifications

**Configurable Alerts:**
- Scan completion
- Critical vulnerabilities found
- Scan failures
- Certificate expiration warnings
- Scheduled scan reminders

**Configure Notifications:**
```
Dashboard → Settings → Notifications
```

### 10. API Access

**RESTful API Endpoints:**

```bash
# Authentication
POST /api/auth/register
POST /api/auth/login
POST /api/auth/verify-otp

# Scanning
POST /api/scan/knockpy
POST /api/scan/subfinder
GET /api/scan/results/:scan_id

# Assets
GET /api/assets
POST /api/assets
PUT /api/assets/:id
DELETE /api/assets/:id

# Statistics
GET /api/stats/overview
GET /api/stats/trends
GET /api/stats/vulnerabilities

# Reports
GET /api/reports/:scan_id/pdf
POST /api/reports/generate
```

**API Documentation:**
```
http://localhost:5000/api/docs
```

---

## 🤖 AI-Powered Recursive Recon

The AI-driven investigation loop leverages Cohere's LLM to make reconnaissance intelligent and adaptive.

### How It Works

```mermaid
graph TB
    A[Initial Reconnaissance] --> B[Data Collection]
    B --> C[Cohere AI Analysis]
    C --> D[Generate Insights]
    D --> E[Suggest Next Steps]
    E --> F[Execute Safe Commands]
    F --> G[Collect Results]
    G --> C
    G --> H[Generate Report]
```

### Features

1. **Intelligent CVE Lookup**
   - Automatic vulnerability database queries
   - Natural language explanations
   - Severity assessment
   - Remediation recommendations

2. **Context-Aware Analysis**
   - Analyzes technology stack
   - Identifies potential attack vectors
   - Suggests targeted scans
   - Prioritizes findings

3. **Adaptive Scanning**
   - Learns from previous results
   - Adjusts scan intensity
   - Focuses on high-value targets
   - Reduces false positives

4. **Safety Controls**
   - Rate limiting (10 requests/minute default)
   - Scope validation (wildcards supported)
   - Command whitelist
   - Human approval gates
   - Audit logging

### Configuration

```python
# Backend/scanner/config.py
AI_RECON_CONFIG = {
    "enabled": True,
    "provider": "cohere",
    "model": "command",
    "max_iterations": 5,
    "rate_limit": "10/minute",
    "scope": ["*.target.com"],
    "require_approval": False,
    "sandbox": True
}
```

### Safety Recommendations

⚠️ **CRITICAL:** Always run AI-powered scanning with:
- Network isolation (Docker containers)
- Strict scope definitions
- Rate limiting enabled
- Command whitelisting
- Comprehensive logging
- Kill-switch mechanism
- Human oversight for production

---

## 🐛 Troubleshooting

### Common Issues

#### Backend won't start

**Error:** `MongoConnectionError: Cannot connect to MongoDB`

**Solution:**
```bash
# Check MongoDB is running
sudo systemctl status mongod

# Start MongoDB
sudo systemctl start mongod

# Or with Docker
docker ps | grep mongo
docker start mongodb
```

---

**Error:** `ImportError: No module named 'flask'`

**Solution:**
```bash
cd Backend
source venv/bin/activate
pip install -r requirements.txt
```

---

#### Celery worker issues

**Error:** `Celery worker not processing tasks`

**Solution:**
```bash
# Check Redis is running
redis-cli ping
# Should return "PONG"

# Restart Celery worker
# Kill existing worker (Ctrl+C)
celery -A celery_worker.celery_app worker --loglevel=info --pool=solo
```

---

**Error:** `ValueError: not enough values to unpack` on Windows

**Solution:**
Use `--pool=solo` flag:
```bash
celery -A celery_worker.celery_app worker --loglevel=info --pool=solo
```

---

#### Frontend issues

**Error:** `npm ERR! Cannot find module`

**Solution:**
```bash
cd Frontend
rm -rf node_modules package-lock.json
npm install
```

---

**Error:** `CORS policy blocked`

**Solution:**
Check Backend CORS configuration in `main.py`:
```python
CORS(app, origins=["http://localhost:3000"])
```

---

#### ZAP connection issues

**Error:** `Connection refused to localhost:8080`

**Solution:**
```bash
# Verify ZAP is running
curl http://localhost:8080

# Start ZAP in daemon mode
zap.sh -daemon -host localhost -port 8080 -config api.key=your_key

# Check firewall rules
sudo ufw status
```

---

#### Scan failures

**Error:** `Tool not found: subfinder`

**Solution:**
```bash
# Install missing tool
go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest

# Or update TOOLS_DIR in .env
TOOLS_DIR=/path/to/tools
```

---

**Error:** `Permission denied: knockpy`

**Solution:**
```bash
# Make tools executable
chmod +x /path/to/tools/*

# Or reinstall with pip
pip install knockpy --upgrade
```

---

#### Email not sending

**Error:** `SMTPAuthenticationError`

**Solution:**
- Verify Gmail App Password (not regular password)
- Enable "Less secure app access" if needed
- Check SMTP settings in `.env`
- Try with different email provider

---

### Debugging Tips

**Enable Debug Logging:**

Backend:
```python
# Backend/main.py
app.config['DEBUG'] = True
```

Celery:
```bash
celery -A celery_worker.celery_app worker --loglevel=debug
```

Frontend:
```bash
npm run dev -- --debug
```

**Check Logs:**
```bash
# Docker logs
docker-compose logs -f backend
docker-compose logs -f frontend

# System logs
tail -f Backend/logs/app.log
tail -f /var/log/mongodb/mongod.log
```

**Database Inspection:**
```bash
# Connect to MongoDB
mongosh
use subdomain_scanner
db.scans.find().pretty()
db.users.find().pretty()
```

---

## 🔒 Security Best Practices

### 1. Authorization & Legal Compliance

❌ **NEVER:**
- Scan targets without written permission
- Test production systems without approval
- Share vulnerability findings publicly before disclosure
- Use the tool for illegal purposes

✅ **ALWAYS:**
- Obtain explicit authorization
- Document permission (contracts, emails)
- Follow responsible disclosure practices
- Respect bug bounty program rules
- Comply with local laws

### 2. API Key Security

```bash
# Rotate keys periodically
# Every 90 days recommended

# Use environment-specific keys
# prod.env, staging.env, dev.env

# Never commit secrets
git add .env  # ❌ NEVER!

# Use secret managers for production
# AWS Secrets Manager, HashiCorp Vault, etc.
```

### 3. Rate Limiting

```python
# Implement aggressive rate limiting
RATE_LIMITS = {
    "subdomain_enum": "100/hour",
    "port_scan": "50/hour",
    "vuln_scan": "10/hour",
    "api_requests": "1000/day"
}
```

### 4. Network Security

```bash
# Use VPN for scanning
# Prevents IP exposure

# Implement egress filtering
# Block outbound to unintended targets

# Use proxy chains
# Add anonymity layer
```

### 5. Data Protection

```python
# Encrypt sensitive data at rest
from cryptography.fernet import Fernet

# Encrypt API keys in database
# Hash passwords (never store plaintext)
# Sanitize user inputs
# Implement access controls
```

### 6. Audit Logging

```python
# Log all critical operations
import logging

logging.info(f"User {user_id} started scan on {target}")
logging.warning(f"Critical vulnerability found: {vuln}")
logging.error(f"Scan failed: {error}")
```

### 7. Incident Response

**Have a plan for:**
- Accidental unauthorized scans
- API key compromise
- Data breaches
- Service abuse
- Legal inquiries

### 8. Production Deployment

```bash
# Use HTTPS only
# Implement WAF
# Regular security updates
# Backup data regularly
# Monitor for anomalies
# Implement intrusion detection
```

---

## 🤝 Contributing

We welcome contributions from the community!

### How to Contribute

1. **Fork the Repository**
   ```bash
   # Click "Fork" on GitHub
   git clone https://github.com/YOUR_USERNAME/Vulnerability_Scanner.git
   ```

2. **Create Feature Branch**
   ```bash
   git checkout -b feature/amazing-feature
   ```

3. **Make Changes**
   - Write clean, documented code
   - Follow existing code style
   - Add tests for new features
   - Update documentation

4. **Test Thoroughly**
   ```bash
   # Run tests
   python -m pytest
   npm test
   ```

5. **Commit Changes**
   ```bash
   git add .
   git commit -m "feat: add amazing feature"
   ```

6. **Push to Fork**
   ```bash
   git push origin feature/amazing-feature
   ```

7. **Create Pull Request**
   - Go to original repository
   - Click "New Pull Request"
   - Describe your changes
   - Link related issues

### Contribution Guidelines

**Code Style:**
- Python: Follow PEP 8
- TypeScript/React: Follow Airbnb style guide
- Use meaningful variable names
- Comment complex logic
- Write self-documenting code

**Commit Messages:**
```bash
feat: add new feature
fix: fix bug
docs: update documentation
style: format code
refactor: refactor code
test: add tests
chore: update dependencies
```

**Pull Request Template:**
```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
Describe testing performed

## Screenshots
If applicable, add screenshots
```

### Areas for Contribution

- 🐛 Bug fixes
- ✨ New features
- 📝 Documentation improvements
- 🧪 Additional tests
- 🎨 UI/UX enhancements
- 🔧 Performance optimizations
- 🌍 Internationalization
- 🔌 New tool integrations

### Code of Conduct

- Be respectful and inclusive
- Provide constructive feedback
- Focus on the code, not the person
- Help newcomers learn
- Follow ethical security practices

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

```
MIT License

Copyright (c) 2026 Vulnerability Scanner Project

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
```

---

## 📞 Support & Contact

### Getting Help

- 📖 **Documentation:** Read this README thoroughly
- 🐛 **Bug Reports:** [Create an issue](https://github.com/Omjee73/Vulnerability_Scanner/issues)
- 💡 **Feature Requests:** [Create an issue](https://github.com/Omjee73/Vulnerability_Scanner/issues)
- 💬 **Discussions:** [GitHub Discussions](https://github.com/Omjee73/Vulnerability_Scanner/discussions)

### Community

- ⭐ Star this repository
- 🍴 Fork and contribute
- 📢 Share with security community
- 🐦 Follow for updates

---

## 🙏 Acknowledgments

This project integrates and builds upon amazing open-source tools:

- **OWASP ZAP** - Web application security scanner
- **Nmap** - Network exploration and security auditing
- **Subfinder** - Subdomain discovery by ProjectDiscovery
- **HTTPx** - HTTP toolkit by ProjectDiscovery
- **DNSx** - DNS toolkit by ProjectDiscovery
- **Knockpy** - DNS reconnaissance
- **WhatWeb** - Web fingerprinting
- **Nikto** - Web vulnerability scanner
- **FFuF** - Web fuzzer
- **testssl.sh** - TLS/SSL testing
- **WPScan** - WordPress security scanner
- **Cohere AI** - Language model for intelligent analysis
- **Flask** - Python web framework
- **React** - Frontend library
- **MongoDB** - Database
- **Redis** - Message broker
- **Celery** - Distributed task queue

Special thanks to the entire security research community!

---

## ⚖️ Disclaimer

This tool is provided for **educational and authorized security testing purposes only**.

**Important:**
- 🚫 Unauthorized scanning is illegal
- ⚠️ Always obtain written permission
- 📋 Follow responsible disclosure
- 🔒 Respect privacy and data protection laws
- ⚖️ Comply with local regulations
- 🎯 Use ethically and responsibly

The authors and contributors are **not responsible** for misuse of this tool. Users are solely responsible for ensuring legal compliance.

---

<div align="center">

## 🌟 Star History

[![Star History Chart](https://api.star-history.com/svg?repos=Omjee73/Vulnerability_Scanner&type=Date)](https://star-history.com/#Omjee73/Vulnerability_Scanner&Date)

---

**Made with ❤️ for the security community**

⭐ **Star this repository if you find it helpful!**

**Last Updated:** January 7, 2026

---

**[⬆ Back to Top](#-vulnerability-scanner)**

</div>

