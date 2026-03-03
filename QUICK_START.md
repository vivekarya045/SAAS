# 🚀 Quick Start: Risk Analysis with Ollama

## One-Line Deploy

```bash
docker-compose up -d
```

That's it! Your system now has AI-powered risk analysis.

---

## What You Get

When you run a Subfinder scan, each subdomain card shows:

```
┌─────────────────────────────────────────┐
│ api.example.com                         │
├─────────────────────────────────────────┤
│ [Status Icons] HTTP✅ SSL⚠️             │
│                                         │
│ IPs, Tech, Certs, etc...               │
├─────────────────────────────────────────┤
│ 🔴 SECURITY RISK ANALYSIS               │
│ Risk Score: 65/100 [████░░░░░░] HIGH  │
│                                         │
│ Summary: Moderate risk due to...       │
│                                         │
│ Identified Risks:                      │
│  • Missing security headers            │
│  • Outdated TLS version               │
│                                         │
│ Recommended Fixes:                     │
│  ✓ Add HSTS header                    │
│  ✓ Upgrade to TLS 1.3                 │
└─────────────────────────────────────────┘
```

---

## How It Works

1. **Docker starts Ollama** (AI model running in container)
2. **Frontend renders subdomain card** 
3. **Card auto-fetches risk analysis** from backend
4. **Backend sends data to Ollama** AI model
5. **AI analyzes and returns risks + fixes**
6. **Card displays colorful risk assessment**

All **automatic**. No configuration needed!

---

## Verify It's Running

```bash
# Check all containers
docker ps

# Should see:
# - flask-backend
# - react-frontend
# - mongo
# - redis
# - ollama ← NEW
# - hexstrike-server
```

---

## First Time Setup (~5 minutes)

1. **Start containers:**
   ```bash
   docker-compose up -d
   ```

2. **Wait for Ollama to pull model** (~2-3 min):
   ```bash
   docker logs ollama
   # Watch for: "pulling mistral" → "success"
   ```

3. **Open Frontend:**
   - Go to http://localhost:5173

4. **Run a scan:**
   - Enter domain → Click scan
   - Wait for subdomains

5. **See risk analysis:**
   - Each card shows "Security Risk Analysis" section
   - Displays score, risks, and fixes

---

## Using Different AI Models

### Fast & Lightweight
```yaml
# In docker-compose.yml, set environment:
OLLAMA_MODEL: phi
```
Or edit `Backend/utils/ollama_risk_analyzer.py`:
```python
OLLAMA_MODEL = "phi"  # Super fast
```

### Balanced (Default)
```python
OLLAMA_MODEL = "mistral"  # Recommended
```

### Conversational
```python
OLLAMA_MODEL = "llama2"  # Chatty but good
```

### Powerful (Slow)
```python
OLLAMA_MODEL = "falcon"  # Needs 16GB+ RAM
```

---

## Troubleshooting

### "Ollama service unavailable"
```bash
docker-compose restart ollama
# Wait 30 seconds, try again
```

### "Analysis still loading"
```bash
# Check if model is pulling
docker logs ollama | tail -20
# First run takes 3-5 min to pull model
```

### Connection refused
```bash
docker ps | grep ollama
# If not running: docker-compose up -d ollama
```

---

## Performance

- **First analysis:** 5-10 seconds (includes model download)
- **Subsequent:** ~3-5 seconds per subdomain
- **Runs in parallel** (doesn't block UI)
- **Memory needed:** ~4GB for Mistral model

---

## Stopping Services

```bash
# Stop all
docker-compose down

# Stop only Ollama
docker-compose stop ollama

# Remove all data (careful!)
docker-compose down -v
```

---

## That's It! 🎉

Your vulnerability scanner now has **AI-powered security insights** directly in the UI.

For detailed docs, see:
- `OLLAMA_RISK_ANALYSIS_SETUP.md` - Full setup guide
- `IMPLEMENTATION_SUMMARY.md` - Technical details

**Questions?** Check logs:
```bash
docker logs flask-backend
docker logs ollama
```
