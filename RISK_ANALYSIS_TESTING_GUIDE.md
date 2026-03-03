# 🧪 Risk Analysis Testing Guide

## Current Status
- ✅ **Backend**: Flask server with new endpoints running
- ✅ **Frontend**: React component updated with risk UI
- ⏳ **Ollama Model**: Downloading Mistral 7B (~4.1GB) - **IN PROGRESS**
- ⏳ **Model Download**: ~40-50% complete (downloading 16 chunks of 273MB each)

---

## What Happens During Ollama Model Download

### First Request Flow:
```
1. You run a Subfinder scan on a domain
2. Subdomain cards appear with basic data (IP, ports, SSL, etc.)
3. Risk Analysis section below each card shows: "🔵 Ollama is initializing"
4. Your browser automatically retries every 5 seconds
5. Once model finishes loading, analysis runs automatically
6. Risk scores appear with identified risks and fixes
```

---

## Step-by-Step Testing Instructions

### **Step 1: Access the Application**
```
URL: http://localhost:5173
```

### **Step 2: Login**
- Use your registered account credentials
- If you don't have an account, create one

### **Step 3: Run a Scan**
1. Go to Dashboard or Scan page
2. Enter a domain (e.g., `study.iitm.ac.in`)
3. Select **"Subfinder"** as the scan type (or Comprehensive)
4. Click **"Start Scan"**

### **Step 4: Watch the Magic**
1. Subdomain cards will start appearing
2. Below each card you'll see the **"Security Risk Analysis"** section
3. **Status Bar** shows:
   - 🔵 **Initializing**: Model is loading (first time only)
   - ⏳ **Loading**: Analysis in progress
   - ✅ **Complete**: Risk data displayed

---

## Expected Output Format

### Each Subdomain Card Will Show:

```
┌─────────────────────────────────────────────────┐
│  🌐 subdomain.domain.com                        │
│  HTTP: ✅  SSL: ✅                              │
├─────────────────────────────────────────────────┤
│  IP: 194.195.113.53  |  Location: Mumbai, India│
│  Ports: 22, 80, 443  |  Tech Stack: 5 items   │
├─────────────────────────────────────────────────┤
│ ⚠️  SECURITY RISK ANALYSIS                      │
│                                                  │
│ Risk Score: 65/100                             │
│ ████████░░ [████████░░░] 65%                    │
│ Risk Level: HIGH                                │
│                                                  │
│ Summary: Subdomain has exposed services...     │
│                                                  │
│ 🔴 Identified Risks:                            │
│   • Open SSH port exposed                       │
│   • Outdated TLS configuration                  │
│   • Missing security headers                    │
│   • Weak SSL certificate                        │
│                                                  │
│ ⚡ Recommended Fixes:                           │
│   ✓ Restrict SSH port to specific IPs          │
│   ✓ Update to TLS 1.3 or higher                │
│   ✓ Add security headers (HSTS, CSP, etc)      │
│   ✓ Renew SSL certificate with longer validity │
└─────────────────────────────────────────────────┘
```

---

## Monitoring Ollama Download

### Check Progress:
```powershell
# See current download status
docker logs ollama 2>&1 | Select-String "downloading|completed"

# Monitor in real-time
docker logs -f ollama
```

### Model Download Stages:
1. **Downloading**: `downloading f5074b1221da in 16 273 MB part(s)` ← **YOU ARE HERE**
2. **Creating**: Ollama processes downloaded layers
3. **Complete**: Ready for analysis

---

## Troubleshooting

### ❌ "Ollama is initializing" message not going away
**Solution**: 
- Wait 2-3 more minutes for model download
- Refresh browser manually
- Check Ollama logs: `docker logs ollama`

### ❌ Risk section shows "Service temporarily unavailable"
**Possible causes**:
- Docker container crashed
- Memory issues
- Network connectivity

**Fix**:
```powershell
# Restart Ollama
docker restart ollama

# Wait 30 seconds and try again
```

### ❌ "Unable to perform AI analysis"
**Possible causes**:
- Ollama model not yet downloaded
- Ollama container not running

**Fix**:
```powershell
# Check Ollama status
docker ps | Select-String ollama

# Check if model exists
docker exec ollama ollama list

# Manual test
curl -X POST http://localhost:11434/api/generate -d '{"model":"mistral","prompt":"test"}' -H "Content-Type: application/json"
```

---

## Performance Notes

### First Scan (With Model Download):
- **Time**: 5-20 minutes (depending on internet)
- **Status**: Model downloading + analysis queued
- **Behavior**: Cards show "Initializing" then auto-complete

### Subsequent Scans (Model Cached):
- **Time**: 3-5 seconds per subdomain
- **Status**: Direct analysis
- **Behavior**: Risk analysis appears immediately

### Per-Subdomain Analysis:
- **Duration**: ~3-5 seconds
- **Resource**: ~2 CPU cores, ~512MB RAM
- **Parallel**: Handled sequentially (one at a time)

---

## API Endpoints Created

### Check Ollama Status
```
GET /api/ollama/status
Authorization: JWT Token
Response: { "status": "online|offline|loading", "model": "mistral" }
HTTP 200: Online ✅
HTTP 202: Loading (retrying) ⏳
HTTP 503: Offline ❌
```

### Analyze Subdomain Risk
```
POST /api/analyze-risk
Authorization: JWT Token
Body: { "subdomain_data": {...} }

Response (Success):
{
  "success": true,
  "analysis": {
    "identified_risks": ["risk1", "risk2", ...],
    "recommended_fixes": ["fix1", "fix2", ...],
    "risk_score": 65,
    "summary": "Brief analysis summary"
  }
}

Response (Loading):
HTTP 202 {
  "status": "loading",
  "message": "Ollama is initializing..."
}
```

---

## Timeline Expectations

| Time | What's Happening |
|------|------------------|
| **Now** | Ollama downloading model (~40% complete) |
| **+5 min** | Model download likely complete |
| **+6 min** | You can start seeing risk analysis |
| **+10 min** | Enough data to see patterns in risks |

---

## Success Indicators ✅

You'll know everything is working when:

1. ✅ Subdomain cards appear after running scan
2. ✅ "Security Risk Analysis" section is visible
3. ✅ Risk score displays (0-100)
4. ✅ Color bar fills based on score:
   - 🔴 Red (80-100): CRITICAL
   - 🟠 Orange (60-79): HIGH
   - 🟡 Yellow (40-59): MEDIUM
   - 🔵 Blue (20-39): LOW
   - 🟢 Green (0-19): MINIMAL
5. ✅ Identified risks list appears
6. ✅ Recommended fixes list appears
7. ✅ Different subdomains have different scores

---

## Common Scenarios

### Scenario 1: High-Risk Subdomain (Score: 85)
```
🔴 CRITICAL
- Multiple open ports exposed
- No security headers
- Self-signed certificate
- Outdated software detected

Recommended: Immediately restrict access, update software, implement WAF
```

### Scenario 2: Medium-Risk Subdomain (Score: 45)
```
🟡 MEDIUM
- HTTP redirects to HTTPS (good)
- Some security headers missing
- TLS 1.2 (should upgrade to 1.3)

Recommended: Add missing security headers, upgrade TLS version
```

### Scenario 3: Low-Risk Subdomain (Score: 15)
```
🟢 MINIMAL
- SSL properly configured
- Good security headers
- IPs properly restricted
- Regular certificate rotation

Recommendation: Continue monitoring and regular security audits
```

---

## Next Actions

### 📍 What to do NOW:
1. Wait for Ollama model to finish downloading
2. Then access http://localhost:5173
3. Run a Subfinder scan on any domain
4. Watch risk analysis populate in real-time

### 🎯 What to do AFTER Testing:
1. Test on multiple domains
2. Compare risk scores
3. Try different scan types
4. Review recommended fixes
5. Plan remediation based on scores

---

## Questions or Issues?

Check logs for debugging:
```powershell
# Backend logs
docker logs flask-backend -f

# Frontend browser console
F12 in browser → Console tab

# Ollama logs
docker logs ollama -f

# Docker network
docker network inspect vulnerability_scanner_default
```

---

**Status**: 🟡 **Model downloading, system ready for testing**  
**Last Updated**: 2026-02-19 10:13 UTC  
**Model Progress**: ~50% complete (estimated 3-8 minutes remaining)
