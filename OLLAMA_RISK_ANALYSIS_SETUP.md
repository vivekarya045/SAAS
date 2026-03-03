# Ollama Risk Analysis Setup Guide

## Overview
This feature uses **Ollama** (AI running in Docker) to analyze subdomain data and provide security risk assessments directly in the UI.

## Architecture

```
Frontend (React)
    ↓
SubdomainCardSubfinder Component
    ↓
POST /api/analyze-risk (Backend)
    ↓
Backend (Flask)
    ↓
Ollama Docker Container (AI Analysis)
    ↓
Risk Analysis Response (JSON)
    ↓
Frontend displays Risk Card with Score & Fixes
```

## Setup Instructions

### 1. **Start Ollama Docker Container**

The `docker-compose.yml` has been updated with Ollama service. To start all services:

```bash
docker-compose up -d
```

This starts:
- **flask-backend** (port 5000)
- **react-frontend** (port 5173)
- **mongo** (port 27017)
- **redis** (port 6379)
- **ollama** (port 11434) ← NEW
- **hexstrike-server** (port 8888)

### 2. **Verify Ollama is Running**

Check if Ollama container is healthy:

```bash
docker ps | grep ollama
```

### 3. **Pull Model to Ollama**

When the first risk analysis is triggered, the backend will automatically pull the **Mistral** model. This happens once during first use.

If you want to manually pull beforehand:

```bash
docker exec ollama ollama pull mistral
```

**Alternative Models** (if you prefer different trade-offs):
- `mistral` (7B, great balance) ← **Recommended**
- `llama2` (7B, conversational)
- `neural-chat` (7B, task-focused)
- `falcon` (40B, powerful but slower)

To change model, edit [Backend/utils/ollama_risk_analyzer.py](Backend/utils/ollama_risk_analyzer.py):
```python
OLLAMA_MODEL = "your-model-name"
```

## How It Works

### Frontend Flow
1. User opens subdomain cards for Subfinder scan
2. Each card automatically calls `/api/analyze-risk` endpoint
3. Risk analysis section shows loading state
4. Once analysis completes, displays:
   - **Risk Score** (0-100) with progress bar
   - **Risk Level** (CRITICAL, HIGH, MEDIUM, LOW, MINIMAL)
   - **Identified Risks** (bulleted list)
   - **Recommended Fixes** (actionable steps)
   - **Summary** (brief overview)

### Backend Flow
1. Receives subdomain JSON data
2. Sends to Ollama API with structured prompt
3. Ollama analyzes the data using Mistral model
4. Extracts JSON from response
5. Returns structured risk analysis to frontend

### Color Coding
- **Red (80+)**: CRITICAL - Immediate action required
- **Orange (60-79)**: HIGH - Address soon
- **Yellow (40-59)**: MEDIUM - Plan fixes
- **Blue (20-39)**: LOW - Monitor
- **Green (0-19)**: MINIMAL - Safe

## Files Modified

1. **docker-compose.yml** ← Added Ollama service
2. **Backend/utils/ollama_risk_analyzer.py** ← NEW utility
3. **Backend/main.py** ← Added `/api/analyze-risk` endpoint
4. **Frontend/src/components/scan/SubdomainCardSubfinder.tsx** ← Added risk section

## Troubleshooting

### Issue: "Ollama service unavailable"
**Solution:**
```bash
# Check if container is running
docker ps | grep ollama

# Start container if stopped
docker-compose up -d ollama

# Check logs
docker logs ollama
```

### Issue: "Analysis incomplete" or generic response
**Solution:**
- Ollama may still be pulling the model (~3-5 min first time)
- Check: `docker logs ollama`
- Manually pull: `docker exec ollama ollama pull mistral`

### Issue: Slow analysis
**Solutions:**
1. Check available memory: `docker stats ollama`
2. Smaller model: Change to `neural-chat` or `phi`
3. Close other resource-intensive apps

### Issue: Port conflict (port 11434 already in use)
**Solution:** Edit docker-compose.yml:
```yaml
ollama:
  ports:
    - "11434:11434"  # Change first number to available port
```

## Optional Enhancements

### 1. **Customize Risk Scoring**
Edit the prompt in `ollama_risk_analyzer.py` to focus on specific risks

### 2. **Add Caching**
Cache identical analyses (same IP/Domain) to speed up repeated scans

### 3. **Batch Analysis**
Analyze multiple subdomains at once instead of sequentially

### 4. **Custom Model Fine-tuning**
Train Ollama model on your vulnerability database

## Performance Notes

- **First Analysis**: ~5-10 seconds (includes model pull)
- **Subsequent**: ~3-5 seconds per subdomain
- **Parallel**: Non-blocking - doesn't freeze UI while analyzing
- **Memory**: Ollama requires ~4GB RAM for Mistral model

## API Endpoint Reference

### POST `/api/analyze-risk`

**request:**
```json
{
  "subdomain_data": {
    "subdomain": "api.example.com",
    "dnsx_a": ["1.2.3.4"],
    "httpx_status_code": 503,
    "ssl_certificate": {...},
    "vulnerabilities": [...],
    ...
  }
}
```

**Response (Success):**
```json
{
  "success": true,
  "analysis": {
    "identified_risks": ["Missing security headers", "Outdated TLS"],
    "recommended_fixes": ["Add security headers", "Update to TLS 1.3"],
    "risk_score": 65,
    "summary": "High risk due to outdated TLS and missing headers"
  },
  "risk_color": "orange",
  "risk_level": "high"
}
```

**Response (Ollama Offline):**
```json
{
  "error": "Failed to connect to Ollama service",
  "status": "offline",
  "fallback_analysis": {...}
}
```

## Next Steps

1. Start Docker containers: `docker-compose up -d`
2. Open Frontend in browser
3. Run a Subfinder scan
4. Wait for risk analysis to complete
5. Review risk cards with security insights

---

**Questions?** Check logs:
```bash
docker logs flask-backend
docker logs ollama
```
