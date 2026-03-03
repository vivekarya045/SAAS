# HexStrike AI - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### 1. Start the Services

```bash
# Terminal 1: Start Flask Server
cd Backend
python main.py

# Terminal 2: Start Celery Worker
cd Backend
python celery_worker.py

# Terminal 3: Start Docker (if using containers)
docker-compose up -d
```

### 2. Test Basic AI Analysis

```bash
# Test AI intelligence gathering
curl -X POST http://localhost:5000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"target": "example.com"}'
```

**Expected Response:**
```json
{
  "status": "success",
  "target": "example.com",
  "analysis": {
    "classification": {"target_type": "domain", "confidence": 100},
    "reconnaissance": {
      "dns_resolved": true,
      "dns_ip": "93.184.216.34",
      "http_accessible": true,
      "https_accessible": true,
      "open_ports": [21, 22, 80, 443, 3306]
    },
    "risk_assessment": {
      "risk_score": 72,
      "risk_level": "HIGH",
      "vulnerability_probability": 0.84
    },
    "technologies": {"Apache": "present", "MySQL": "5.7", "PHP": "7.4"},
    "attack_vectors": ["SQL Injection", "XSS", "RCE via PHP"],
    "selected_tools": [...],
    "scan_strategy": "balanced",
    "duration_estimate": "18 minutes",
    "coverage": {"percentage": 89, "scope": "Comprehensive"}
  }
}
```

### 3. Test AI Tool Selection

```bash
# Test AI-selected tools for a target
curl -X POST http://localhost:5000/api/tools/optimal \
  -H "Content-Type: application/json" \
  -d '{"target": "wordpress-site.com"}'
```

**What to Look For:**
- ✅ Different tools for different targets
- ✅ wpscan included for WordPress
- ✅ sqlmap included if MySQL detected
- ✅ Coverage 60-100% depending on complexity

### 4. Run Full Scan

```bash
# Start AI-orchestrated multi-level scan
curl -X POST http://localhost:5000/api/scan/full \
  -H "Content-Type: application/json" \
  -d '{"domain": "example.com"}'
```

**Monitor Progress:**
```
[STEP 1] AI Analysis...
[STEP 2] Subdomain Discovery...
[STEP 3] Level 1 Scan...
[STEP 4] Level 2 Scan (Adaptive)...
[STEP 5] Level 3 Scan (Risk-Aware)...
```

### 5. Check Results

```bash
# View stored results
curl http://localhost:5000/api/results/example.com

# Expected: All vulnerabilities found with AI metadata
```

---

## 🧪 Quick Test Scenarios

### Scenario A: Low-Risk Website
```bash
curl -X POST http://localhost:5000/api/analyze \
  -d '{"target": "static-site-no-db.com"}'
```
**Expected:**
- Risk Score: 10-20 (LOW)
- Tools: 2-4 discovery-only
- Duration: 5-8 minutes

### Scenario B: WordPress Site
```bash
curl -X POST http://localhost:5000/api/analyze \
  -d '{"target": "mywordpress.com"}'
```
**Expected:**
- Risk Score: 40-60 (MEDIUM)
- Tools: 6-8 (includes wpscan)
- Duration: 12-15 minutes

### Scenario C: Exposed Database
```bash
curl -X POST http://localhost:5000/api/analyze \
  -d '{"target": "internal-db.company.com"}'
```
**Expected:**
- Risk Score: 75-95 (CRITICAL)
- Tools: 10-12 (includes sqlmap)
- Duration: 25-30 minutes

### Scenario D: Direct IP
```bash
curl -X POST http://localhost:5000/api/analyze \
  -d '{"target": "192.168.1.100"}'
```
**Expected:**
- Risk Score: 50+ (at minimum)
- Tools: 8-12 (aggressive)
- Duration: 20+ minutes

---

## 📊 Understanding the Output

### Risk Score Breakdown

```
MINIMAL (0-19)   ████░░░░░░ 10% coverage    → Passive scan only
LOW     (20-39)  ████████░░ 60-75% coverage → Quick scan
MEDIUM  (40-59)  ██████████ 75-87% coverage → Balanced scan
HIGH    (60-79)  ██████████ 87-92% coverage → Comprehensive scan
CRITICAL(80+)    ██████████ 92-100% coverage → Aggressive scan
```

### What Risk Score Means

| Score | What It Means | Example |
|-------|---------------|---------|
| 5-15  | Minimal exposure, low risk | Static website, CDN-only |
| 20-35 | Limited attack surface | Standard web app, no database |
| 40-60 | Moderate exposure level | Web app with database |
| 65-80 | High exposure, many vectors | Multiple services, exposed DB |
| 85+   | Critical exposure | Direct IP, many open ports |

### Coverage Percentage Interpretation

- **40-60%**: Basic discovery only (LOW risk)
- **60-75%**: Discovery + some vulnerability (LOW-MEDIUM risk)
- **75-87%**: Good coverage including deep analysis (MEDIUM-HIGH)
- **87-100%**: Complete coverage, all vectors (HIGH-CRITICAL)

---

## 🔍 Key Indicators of AI Working

### ✅ Indicators AI is Functioning

1. **Different Risk Scores**
   ```bash
   example.com          → Risk: 20 (LOW)
   wordpress.com        → Risk: 55 (MEDIUM)
   exposed-db.com       → Risk: 85 (CRITICAL)
   # NOT always same score
   ```

2. **Different Tool Counts**
   ```bash
   Low risk site        → 3 tools
   WordPress site       → 7 tools
   Exposed database     → 12 tools
   # Tool count varies with risk
   ```

3. **Technology-Triggered Tools**
   ```bash
   WordPress detected   → sqlmap added? NO ❌
   WordPress detected   → wpscan added? YES ✅
   MySQL detected       → wpscan added? NO ❌
   MySQL detected       → sqlmap added? YES ✅
   ```

4. **Tool Reasoning**
   Each tool should have a reason:
   ```
   "sqlmap" → "MySQL detected on port 3306"
   "wpscan" → "WordPress 5.8 identified in HTTP headers"
   "nmap" → "Port 22 open - aggressive SSH probing"
   # NOT generic reasons like "web scanning"
   ```

5. **Logs Show Decisions**
   ```
   [AI] Classification: domain (confidence: 100)
   [AI] Risk Factor: +10 (direct IP)
   [AI] Risk Factor: +5 (open port: 22)
   [AI] Risk Assessment: Score 72/100 → HIGH
   [AI] Technology: Detected MySQL 5.7
   [AI] Tool Added: sqlmap (MySQL detected)
   # Detailed decision logging present
   ```

---

## 🐛 Troubleshooting

### Problem: Always Returns Same Risk Score

**Cause**: Reconnaissance not running
**Solution**:
```bash
# Check if naabu port scanner working
python Backend/utils/tool_executor.py test_naabu example.com

# Check DNS resolution
python -c "import socket; print(socket.gethostbyname('example.com'))"
```

### Problem: No Tools Being Added for Technology

**Cause**: Technology detection not working
**Solution**:
```bash
# Test tech detection directly
curl -X POST http://localhost:5000/api/analyze \
  -d '{"target": "wordpress.com"}' | grep technologies

# Should show "WordPress": "5.x"
```

### Problem: Same Tools for All Targets

**Cause**: Tool selection not using AI
**Solution**:
```bash
# Verify _select_optimal_tools_ai() is being called
grep -n "_select_optimal_tools_ai" Backend/hexstrike_server.py

# Should see it called from _perform_ai_analysis()
```

### Problem: Duration Estimate Always Same

**Cause**: Duration estimation not tool-dependent
**Solution**:
```bash
# Check duration calculation
curl -X POST http://localhost:5000/api/analyze \
  -d '{"target": "low-risk.com"}' | grep duration_estimate

curl -X POST http://localhost:5000/api/analyze \
  -d '{"target": "high-risk.com"}' | grep duration_estimate

# Should be different (5-8 min vs 25-30 min)
```

---

## 📈 Performance Expectations

### Analysis Speed

```
Task                  Expected Time
─────────────────────────────────
DNS Resolution        < 1 second
HTTP Probing          < 2 seconds
Port Scanning         2-5 seconds
Tech Detection        < 1 second
Risk Calculation      < 1 second
Tool Selection        < 1 second
─────────────────────────────────
Total AI Analysis     2-5 seconds
```

### Scan Duration Expectations

```
Risk Level   Tools   Duration    How to Speed Up
──────────────────────────────────────────────
MINIMAL      2-3     3-5 min     (Can't, already fastest)
LOW          4-5     6-8 min     (Can't, already fast)
MEDIUM       6-7     12-15 min   Reduce timeout, fewer tools
HIGH         8-10    18-22 min   Parallel execution, faster network
CRITICAL     10-12   25-30 min   More workers, reduce timeouts
```

---

## 🔐 Security Considerations

### Be Careful When Testing

⚠️ **Never scan targets you don't own or have permission to scan**

### Safe Test Targets

✅ Use these for safe testing:
- `example.com` - Owned by IANA, safe to scan
- `testphp.vulnweb.com` - Intentional vulnerable test site
- Your own domains
- Internal test servers
- AWS/Azure test instances

❌ Don't use for testing:
- Production systems you don't own
- Third-party services without permission
- Competitors' systems
- Government websites

---

## 📚 Documentation Files

The following documents are available for deep dives:

1. **HEXSTRIKE_AI_IMPLEMENTATION.md** 
   - Full architecture and 5-stage pipeline
   - Detailed algorithm explanations
   - Use when: Understanding "how it works"

2. **HEXSTRIKE_AI_TESTING.md**
   - 10+ test scenarios
   - Expected outputs
   - Use when: Running tests

3. **HEXSTRIKE_AI_SUMMARY.md**
   - Executive summary
   - Key metrics and statistics
   - Use when: Presenting to stakeholders

4. **HEXSTRIKE_AI_CODE_CHANGES.md**
   - Detailed code modifications
   - Before/after comparisons
   - Use when: Understanding specific code

5. **HEXSTRIKE_AI_VERIFICATION_CHECKLIST.md**
   - Pre-deployment verification
   - 100+ checkboxes
   - Use when: Preparing for production

---

## 🎯 Common API Patterns

### Pattern 1: Single Target Analysis
```bash
# Analyze one target
curl -X POST http://localhost:5000/api/analyze \
  -d '{"target": "'$TARGET'"}'
```

### Pattern 2: Tool Discovery
```bash
# See what tools will be used
curl -X POST http://localhost:5000/api/tools/optimal \
  -d '{"target": "'$TARGET'"}'
```

### Pattern 3: Batch Analysis
```bash
#!/bin/bash
for domain in example.com test.com site.com; do
  echo "Analyzing $domain..."
  curl -X POST http://localhost:5000/api/analyze \
    -d "{\"target\": \"$domain\"}"
  echo ""
done
```

### Pattern 4: Risk-Based Decision Making
```python
import requests

target = "example.com"
response = requests.post(
    "http://localhost:5000/api/analyze",
    json={"target": target}
)

risk = response.json()["analysis"]["risk_assessment"]["risk_level"]

if risk == "CRITICAL":
    print("⚠️ CRITICAL - Run full aggressive scan")
    # Run full scan
elif risk == "HIGH":
    print("⚠ HIGH - Run comprehensive scan")
    # Run standard scan
else:
    print("ℹ️ LOW - Run quick scan")
    # Run quick scan
```

---

## ⚡ Pro Tips

### Tip 1: Batch Similar Targets
```bash
# Scan WordPress sites with standardized settings
for site in $WORDPRESS_SITES; do
  curl -X POST http://localhost:5000/api/scan/full \
    -d "{\"domain\": \"$site\"}"
done
```

### Tip 2: Use Risk Score for Prioritization
High risk targets → scan first (more vulnerabilities likely)
Low risk targets → scan later (quick pass-through)

### Tip 3: Monitor Logs During Scan
```bash
# In separate terminal
tail -f logs/hexstrike.log | grep "AI Added"
# See what tools are being added in real-time
```

### Tip 4: Cache Results
```bash
# Avoid re-scanning same target
curl http://localhost:5000/api/results/$DOMAIN
# Returns cached results if recent
```

### Tip 5: Understand Coverage Score
Coverage < 60% → Might miss vulnerabilities
Coverage > 85% → Comprehensive coverage
Aim for 85%+ on important targets

---

## 🆘 Need Help?

### Check Logs
```bash
tail -f logs/hexstrike.log
# Shows all AI decisions in real-time
```

### Test Connectivity
```bash
# Is the server running?
curl http://localhost:5000/api/health

# Is Celery running?
python Backend/celery_worker.py --inspect active

# Is MongoDB running?
python -c "from pymongo import MongoClient; MongoClient().admin.command('ping')"
```

### Verify Imports
```bash
python -c "
import socket      # For DNS
import subprocess  # For tools
import requests    # For HTTP
import re          # For parsing
import json        # For data
print('✅ All imports OK')
"
```

---

## 📞 Support & Feedback

### If AI Decisions Seem Wrong

1. Check logs for decision details
2. Review the reconnaissance data
3. Verify technologies were detected correctly
4. Check risk scoring logic

### If You Find a Bug

1. Note exact command that caused issue
2. Copy the error log
3. Note target that triggered bug
4. Report with reproduction steps

---

## ✅ You're Ready!

Your HexStrike AI is operational. Start with Pattern 1 (single target analysis) and work up to full scans.

**Remember:** 
- ✅ Different targets get different tools
- ✅ Tools chosen based on actual data
- ✅ Coverage optimized per target
- ✅ Every decision logged

**Good luck scanning! 🚀**
