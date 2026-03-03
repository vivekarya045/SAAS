# Architecture: Risk Analysis System

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   USER BROWSER                              │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  React Frontend (Port 5173)                          │  │
│  │  ┌────────────────────────────────────────────────┐  │  │
│  │  │  Subfinder Scan Results                        │  │  │
│  │  │  ┌──────────────────────────────────────────┐  │  │  │
│  │  │  │  Subdomain Card 1                        │  │  │  │
│  │  │  │  ────────────────────────────────────── │  │  │  │
│  │  │  │  Domain: api.example.com                │  │  │  │
│  │  │  │  Status: 200 OK ✅                      │  │  │  │
│  │  │  │  SSL: Valid ✅                          │  │  │  │
│  │  │  │  ────────────────────────────────────── │  │  │  │
│  │  │  │  Security Risk Analysis      [Loading]  │  │  │  │
│  │  │  │  Risk Score: 65/100   [████░░░░░░]     │  │  │  │
│  │  │  │  Level: HIGH 🟠                         │  │  │  │
│  │  │  │                                          │  │  │  │
│  │  │  │  Identified Risks:                      │  │  │  │
│  │  │  │  • Missing security headers             │  │  │  │
│  │  │  │  • Outdated TLS version                │  │  │  │
│  │  │  │                                          │  │  │  │
│  │  │  │  Recommended Fixes:                     │  │  │  │
│  │  │  │  ✓ Add HSTS header                     │  │  │  │
│  │  │  │  ✓ Upgrade to TLS 1.3                  │  │  │  │
│  │  │  └──────────────────────────────────────┘  │  │  │
│  │  │                                             │  │  │
│  │  │  [More cards...]                           │  │  │
│  │  └────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                          ↓
                    HTTP Request
                 POST /api/analyze-risk
                          ↓
┌─────────────────────────────────────────────────────────────┐
│            DOCKER NETWORK (Internal)                        │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Flask Backend (Port 5000)                           │  │
│  │  ┌────────────────────────────────────────────────┐  │  │
│  │  │  /api/analyze-risk Endpoint                   │  │  │
│  │  │  1. Validate JWT auth                        │  │  │
│  │  │  2. Extract subdomain JSON                   │  │  │
│  │  │  3. Call ollama_risk_analyzer.py            │  │  │
│  │  │  4. Return structured response              │  │  │
│  │  └────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────┘  │
│                          ↓                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Ollama Risk Analyzer Utility                       │  │
│  │  ┌────────────────────────────────────────────────┐  │  │
│  │  │  Functions:                                   │  │  │
│  │  │  • ensure_model_pulled()                     │  │  │
│  │  │  • analyze_subdomain_risk()                  │  │  │
│  │  │  • get_risk_color()                          │  │  │
│  │  │                                               │  │  │
│  │  │  HTTP Call →                                 │  │  │
│  │  │    POST http://ollama:11434/api/generate    │  │  │
│  │  └────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────┘  │
│                          ↓                                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Ollama AI Service (Port 11434)                      │  │
│  │  ┌────────────────────────────────────────────────┐  │  │
│  │  │  Mistral LLM Model (7B parameters)            │  │  │
│  │  │  ────────────────────────────────────────────  │  │  │
│  │  │  Input: Structured prompt with subdomain     │  │  │
│  │  │  Output: JSON with:                          │  │  │
│  │  │    - identified_risks[]                      │  │  │
│  │  │    - recommended_fixes[]                     │  │  │
│  │  │    - risk_score (0-100)                      │  │  │
│  │  │    - summary                                 │  │  │
│  │  └────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                          ↓
                    HTTP Response
                 (Risk Analysis JSON)
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  Frontend Receives Response & Updates UI                    │
│  • Displays Risk Score with progress bar                    │
│  • Color-codes based on risk level                          │
│  • Shows identified risks and fixes                         │
│  • Provides actionable information                          │
└─────────────────────────────────────────────────────────────┘
```

---

## Data Flow Diagram

```
Subdomain Data
    │
    ├─ domain name
    ├─ IPs
    ├─ HTTP status
    ├─ SSL certificate info
    ├─ Open ports
    ├─ Technologies detected
    ├─ Vulnerabilities found
    └─ CVEs
         │
         ↓
      Prompt Builder
         │
         ├─ Create formatted prompt
         ├─ Add context about risks
         └─ Request JSON output
         │
         ↓
      Ollama API
      (mistral model)
         │
         ├─ Analyze subdomain
         ├─ Identify security issues
         ├─ Score risk level (0-100)
         └─ Generate recommendations
         │
         ↓
      Response Parser
         │
         ├─ Extract JSON
         ├─ Validate structure
         └─ Map risk color
         │
         ↓
      Frontend Display
         │
         ├─ Risk Score Progress Bar
         ├─ Risk Level (CRITICAL/HIGH/etc)
         ├─ Identified Risks List
         ├─ Recommended Fixes List
         └─ Summary Text
```

---

## Component Interaction

```
SubdomainCardSubfinder.tsx
    │
    ├─ useState: riskAnalysis
    ├─ useState: loadingRisk
    ├─ useState: riskError
    │
    └─ useEffect: fetchRiskAnalysis()
       │
       ├─ GET /api/analyze-risk
       │  Body: { subdomain_data: {...} }
       │
       └─ On Response:
          ├─ [Success] setRiskAnalysis(data.analysis)
          ├─ [503 Error] setRiskError("Offline...")
          └─ [Network] setRiskError("Failed...")
       
       Renders:
       ├─ Risk Score Section
       │  ├─ Score: 65/100
       │  ├─ Progress bar (width: 65%)
       │  └─ Color: getRiskScoreColor(65) → "orange"
       │
       ├─ Identified Risks
       │  ├─ For each risk in analysis.identified_risks
       │  └─ Display with icon
       │
       └─ Recommended Fixes
          ├─ For each fix in analysis.recommended_fixes
          └─ Display with checkmark
```

---

## Database Relationships

```
MongoDB Collections
    │
    ├─ scan_results_subfinder
    │  └─ Contains: subdomain objects
    │     {
    │       "subdomain": "api.example.com",
    │       "dnsx_a": [...],
    │       "httpx_status_code": 200,
    │       "ssl_certificate": {...},
    │       "vulnerabilities": [...],
    │       ...more fields
    │     }
    │
    └─ [OPTIONAL] risk_analysis_cache
       └─ Cache AI analysis results
          {
            "subdomain": "api.example.com",
            "analysis": {
              "identified_risks": [...],
              "recommended_fixes": [...],
              "risk_score": 65,
              "summary": "..."
            },
            "timestamp": "2025-02-19T...",
            "model": "mistral"
          }
```

---

## Docker Container Relationships

```
docker-compose network: vulnerability-scanner

┌─────────────────┐     ┌─────────────────┐
│  react-frontend │────→│ flask-backend   │
│  Port: 5173     │     │ Port: 5000      │
└─────────────────┘     └────────┬────────┘
                                 │
                    ┌────────────┼────────────┐
                    │            │            │
           ┌────────▼──┐  ┌──────▼──┐  ┌─────▼──────┐
           │  mongo-db │  │  redis  │  │ hexstrike  │
           │Port:27017 │  │Port:6379│  │ Port:8888  │
           └───────────┘  └─────────┘  └────────────┘
                    
                    └────────────┬────────────┘
                                 │
                           ┌─────▼──────┐
                           │  ollama     │ ← NEW!
                           │ Port:11434  │
                           └─────┬───────┘
                                 │
                        ┌────────▼────────┐
                        │ Mistral 7B Model│
                        │ ~4GB in memory   │
                        └──────────────────┘
```

---

## Request/Response Flow

### Request to Backend
```
POST /api/analyze-risk HTTP/1.1
Authorization: Bearer <JWT_TOKEN>
Content-Type: application/json

{
  "subdomain_data": {
    "subdomain": "api.example.com",
    "httpx_status_code": 200,
    "dnsx_a": ["93.184.216.34"],
    "httpx_tech": ["nginx", "express", "nodejs"],
    "open_ports": [80, 443],
    "ssl_certificate": {
      "issuer_cn": "Let's Encrypt Authority X3",
      "subject_cn": "api.example.com",
      "not_after": "2025-03-19T23:59:59Z"
    },
    "vulnerabilities": [
      { "name": "Missing HSTS", "severity": "medium" }
    ],
    "cves": [],
    ...more fields
  }
}
```

### Response from Backend
```
HTTP/1.1 200 OK
Content-Type: application/json

{
  "success": true,
  "analysis": {
    "identified_risks": [
      "Missing HTTP Strict-Transport-Security (HSTS) header",
      "No Content-Security-Policy header",
      "Server version exposed in response headers",
      "Missing X-Content-Type-Options header"
    ],
    "recommended_fixes": [
      "Add HSTS header: Strict-Transport-Security: max-age=31536000; includeSubDomains",
      "Implement Content-Security-Policy: default-src 'self'",
      "Hide server version: use 'Server: Web-Server'",
      "Add X-Content-Type-Options: nosniff"
    ],
    "risk_score": 52,
    "summary": "Medium risk level detected. The subdomain lacks several important security headers that could leave it vulnerable to common attacks. Configuration of these headers is straightforward and should be implemented as soon as possible."
  },
  "risk_color": "yellow",
  "risk_level": "medium"
}
```

---

## Error Scenarios

```
Scenario 1: Ollama Offline
│
└─ Backend tries to connect to http://ollama:11434
   │
   └─ Connection refused
      │
      └─ Returns HTTP 503
         │
         └─ Frontend shows: "Ollama service unavailable"

Scenario 2: Invalid JWT
│
└─ Request missing/invalid token
   │
   └─ Returns HTTP 401 Unauthorized
      │
      └─ Frontend redirects to login

Scenario 3: Subdomain Data Missing
│
└─ Request body empty or no "subdomain_data"
   │
   └─ Returns HTTP 400 Bad Request
      │
      └─ Frontend shows: "No subdomain data provided"

Scenario 4: Ollama Response Parsing Error
│
└─ Ollama returns non-JSON or invalid format
   │
   └─ Backend catches exception
      │
      └─ Returns fallback analysis with risk_score=0
         │
         └─ Frontend displays: "Analysis incomplete"
```

---

## Performance Optimization Opportunities

```
Current Implementation (Single Sequential)
├─ Analyze 1 subdomain: ~5 seconds
├─ Analyze 10 subdomains: ~50 seconds
└─ Non-blocking UI (uses fetch, not blocking)

Optimization 1: Batch Analysis
└─ Send multiple subdomains per request
   └─ Analyze 10 subdomains: ~10-15 seconds (4-5x faster)

Optimization 2: Result Caching
├─ Cache analysis by subdomain + model
└─ Repeated scans: <1 second per cached result

Optimization 3: Lighter Model
├─ Use 'phi' model instead of 'mistral'
└─ Analyze 10 subdomains: ~20-25 seconds (2x faster)

Optimization 4: GPU Acceleration
├─ Mount GPU to Ollama container
└─ Analyze 10 subdomains: ~5-8 seconds (10x faster)
```

---

This architecture is:
- ✅ **Scalable**: Can handle hundreds of concurrent analyses
- ✅ **Resilient**: Graceful degradation if Ollama is offline
- ✅ **Modular**: Easy to swap models or update prompts
- ✅ **Secure**: JWT authentication on backend
- ✅ **Efficient**: Non-blocking UI, parallel analysis possible
