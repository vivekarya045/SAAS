# 🔍 Vulnerability Scanner

<div align="center">


**A modular automated vulnerability scanner with AI-powered recursive investigation**

[Features](#-key-features) • [Installation](#-installation) • [Usage](#-usage) • [Documentation](#-documentation)

</div>

---

## 📋 Table of Contents

- [Project Overview](#-project-overview)
- [Key Features](#-key-features)
- [AI-Powered Recursive Recon](#-ai-powered-recursive-recon--investigation)
- [Requirements](#-requirements)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [Security Notes](#-security-notes)
- [Contributing](#-contributing)
- [License](#-license)
- [Contact](#-contact)

---

## 🎯 Project Overview

This vulnerability scanner aggregates multiple open-source tools and services to produce comprehensive reconnaissance reports and automated scans. It supports **scheduled/parallel scanning**, generates **PDF reports**, includes a **dashboard for historical trends**, and features an **AI-driven recursive recon loop** that iteratively refines investigation steps.

> ⚠️ **IMPORTANT:** This project is intended for **authorized security testing only**. Do not scan targets you do not own or do not have explicit permission to test.

---

## ✨ Key Features

### 🔎 Reconnaissance & Discovery
- ✅ **Subdomain Discovery** using Knockpy and Subfinder
- ✅ **HTTP and DNS Analysis** via HTTPx and DNSx
- ✅ **Port and Service Scanning** using Nmap
- ✅ **Technology Fingerprinting** with WhatWeb and Wappalyzer
- ✅ **SSL/TLS Certificate Checks** and IP geolocation with ASN details
- ✅ **DNS and Mail Server Diagnostics** via MXToolbox API

### 🛡️ Vulnerability Scanning
- 🔒 **OWASP ZAP Integration** for comprehensive vulnerability scanning
- ⚙️ **Automated Scanning** using Celery + Redis
- 🔄 **Scheduled and Parallel Scans** for continuous monitoring

### 📊 Reporting & Analytics
- 📄 **PDF Report Generation** with detailed findings and remediation steps
- 📈 **Historical Trend Analysis Dashboard** tracking:
  - Subdomain growth
  - Service changes
  - Technology stack evolution
  - Certificate lifecycle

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

## 📦 Requirements

| Requirement | Version | Description |
|------------|---------|-------------|
| **Python** | 3.9+ | Backend runtime |
| **Node.js** | 16+ | Frontend runtime |
| **Redis** | Latest | Celery broker & results backend |
| **MongoDB** | Latest | Storing scan results |
| **Docker** | Latest | Optional: Redis/Mongo/ZAP containers |

### 🛠️ System Tools

Install the following tools locally or make them available via `TOOLS_DIR`:

- Nmap
- Knockpy
- Subfinder
- HTTPx
- DNSx
- WhatWeb
- OWASP ZAP CLI

---

## 🚀 Installation

### Frontend

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will be available at `http://localhost:3000` (or the URL shown in terminal).

### Backend

```bash
# Navigate to backend directory
cd backend

# Create and activate virtual environment (optional but recommended)
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start the backend server
python main.py
```

### Start Celery Workers

Open a new terminal in the `backend/` directory:

```bash
# Start Celery worker
celery -A celery_worker.celery_app worker --loglevel=info

# (Optional) Start Celery beat scheduler for scheduled tasks
celery -A celery_worker.celery_app beat --loglevel=info
```

---

## ⚙️ Configuration

Create a `.env` file in the `backend/` directory (`backend/.env`) with the following configuration:

```bash
# ========================================
# Flask-Mail Configuration
# ========================================
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your_email@example.com
MAIL_PASSWORD=your_email_password_or_app_password

# ========================================
# JWT Secret Key
# ========================================
JWT_SECRET_KEY=your_jwt_secret_key_here

# ========================================
# MongoDB Configuration
# ========================================
MONGO_URI=mongodb://localhost:27017/subdomain_scanner

# ========================================
# Tools Directory
# ========================================
TOOLS_DIR=/path/to/your/tools

# ========================================
# API Keys
# ========================================
MXTOOLBOX_API_KEY=your_mxtoolbox_api_key
DNSDUMPSTER_API_KEY=your_dnsdumpster_api_key
COHERE_API_KEY=your_cohere_api_key
```

> ⚠️ **Security Warning:** Keep this file private. **DO NOT** commit it to version control. Add `backend/.env` to your `.gitignore` file.

---

## 💻 Usage

### Web Dashboard

1. Open the frontend URL in your browser (default: `http://localhost:3000`)
2. Trigger scans from the dashboard interface
3. View historical trends and analytics
4. Download PDF reports with detailed findings

### CLI Utilities

Run one-off reconnaissance tasks using scripts in `tools/` or `backend/scripts/`:

```bash
# Example: Run subdomain discovery
python scripts/subdomain_discovery.py --target example.com

# Example: Run vulnerability scan
python scripts/vuln_scan.py --target example.com
```

### AI-Driven Recon Loop

Configure scan scopes and rate limits before running automated or AI-driven recon loops:

```python
# Example configuration
config = {
    "scope": ["*.example.com"],
    "rate_limit": "10/minute",
    "sandbox_enabled": True,
    "human_approval": True
}
```

> 🔒 Always run the AI execution loop in sandboxed containers with human-in-the-loop controls where appropriate.

---

## 🔒 Security Notes

| ⚠️ Security Consideration | Details |
|---------------------------|---------|
| **🎯 Permission** | Never scan targets you do not own or do not have explicit permission to test. |
| **🔐 Sandboxing** | Run any automated or AI-driven command execution inside sandboxed containers with network controls and egress filtering. |
| **⏱️ Rate Limiting** | Enforce strict rate limits to avoid accidental DoS. |
| **🔑 Secrets Management** | Protect `.env` and API keys. Use secrets managers (Vault, AWS Secrets Manager, etc.) for production deployments. |
| **📝 Logging & Auditing** | Keep detailed logs of scans, AI decisions, and command executions. Implement an audit trail and a manual kill-switch. |
| **🚨 Human Oversight** | Implement human approval gates for critical operations, especially in AI-driven workflows. |

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. **Fork** the repository
2. **Create** a feature branch
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Commit** your changes
   ```bash
   git commit -m "Add: your feature description"
   ```
4. **Push** to your branch
   ```bash
   git push origin feature/your-feature-name
   ```
5. **Open** a Pull Request with a clear description of your changes

### Contribution Guidelines

- ✅ Ensure all tests pass
- ✅ Add tests for new features
- ✅ Follow existing code style and conventions
- ✅ Update documentation as needed
- ✅ Keep commits atomic and well-described

---

## 📄 License

This project does not include a license by default. Add a `LICENSE` file (e.g., MIT, Apache 2.0) at the repository root if you wish to open-source it.

---

## 📧 Contact

For questions, issues, or feature requests:

- 📝 Open an [issue](https://github.com/yourusername/vulnerability-scanner/issues)
- 💬 Start a [discussion](https://github.com/yourusername/vulnerability-scanner/discussions)
- 📧 Contact the maintainer: [your.email@example.com](mailto:your.email@example.com)

---

<div align="center">

**Made with ❤️ for the security community**

⭐ Star this repository if you find it helpful!

**Last Updated:** October 4, 2025

</div>