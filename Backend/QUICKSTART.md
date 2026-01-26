# 🚀 Quick Start Guide - Vulnerability Scanner

## 1️⃣ One-Time Setup (5 minutes)

```bash
# Navigate to backend
cd Backend

# Install Python dependencies
pip install -r requirements.txt

# Initialize tools (auto-downloads all tools)
python init_tools.py
```

**That's it! Tools are ready.**

## 2️⃣ Start the Server

```bash
# From Backend directory
python main.py
```

Server starts at: `http://localhost:5000`

## 3️⃣ Run Your First Scan

### Option A: Browser/curl
```bash
curl -N "http://localhost:5000/scan/comprehensive?domain=example.com"
```

### Option B: Frontend
Your existing frontend can now use:
```
GET /scan/comprehensive?domain=<target>
```

## 📊 What Happens During a Scan?

```
1. Subfinder  → Finds all subdomains (30s)
2. DNSx       → Resolves DNS records (5s)
3. HTTPx      → Probes web services (1m)
4. Nuclei     → Scans vulnerabilities (5m)
5. MongoDB    → Stores everything
6. Frontend   → Real-time updates via SSE
```

**Total time**: ~6-7 minutes for typical domain

## 📁 Where's the Data?

**MongoDB Collection**: `scan_results_subfinder`

**Each scan has unique `scan_id`**: `20260124103045_a1b2c3d4`

**View results:**
```
GET /resultssubfinder           # Latest scan
GET /resultssubfinder?scan_id=<id>  # Specific scan
```

## 🔧 Tools Included (Auto-Installed)

- ✅ **Subfinder** v2.6.3 - Subdomain enumeration
- ✅ **DNSx** v1.2.3 - DNS resolution
- ✅ **HTTPx** v1.3.7 - HTTP/HTTPS probing
- ✅ **Nuclei** v3.1.5 - Vulnerability scanning
- ✅ **ffuf** v2.1.0 - Directory fuzzing

**Location**: `Backend/tools/`

## ⚙️ Automated Scans (Optional)

### Start Celery for scheduled scans:

```bash
# Terminal 1: Worker
celery -A tasks worker --loglevel=info

# Terminal 2: Scheduler
celery -A tasks beat --loglevel=info
```

**Default schedule**: Daily at 9 AM IST (configure in `tasks.py`)

## 🐛 Quick Troubleshooting

### Problem: Tools not found
**Solution**: `python init_tools.py`

### Problem: Scan fails
**Solution**: Check server logs, verify MongoDB running

### Problem: No data in UI
**Solution**: Check MongoDB collection `scan_results_subfinder`

### Problem: Slow scans
**Solution**: Normal - Nuclei takes 5-10 minutes

## 📝 Important Commands

```bash
# Test everything
python test_setup.py

# Initialize tools only
python init_tools.py

# Start server
python main.py

# Check tool installation
ls tools/

# View MongoDB data
mongo
> use subdomain_scanner
> db.scan_results_subfinder.find().limit(1).pretty()
```

## 🎨 Frontend Integration Example

```javascript
// Connect to scan endpoint
const eventSource = new EventSource(
  `/scan/comprehensive?domain=${domain}`,
  { withCredentials: true }
);

// Handle messages
eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);
  
  if (data.type === 'log') {
    console.log(data.message);  // Show progress
  } else if (data.type === 'done') {
    eventSource.close();
    loadResults();  // Scan complete
  }
};
```

## 📚 Full Documentation

- **Tool Setup**: `TOOLS_README.md`
- **Implementation Details**: `IMPLEMENTATION_SUMMARY.md`
- **Original README**: `README.md`

## ✅ Checklist

Before first scan:
- [ ] Python dependencies installed
- [ ] Tools initialized (`python init_tools.py`)
- [ ] MongoDB running
- [ ] Server started (`python main.py`)
- [ ] Frontend connected to new endpoint

## 🎯 Success Indicators

✅ Tools downloaded: Check `Backend/tools/` has 5 executables
✅ Server running: See "Running on http://0.0.0.0:5000"
✅ Scan works: SSE stream shows progress
✅ Data stored: MongoDB has documents in `scan_results_subfinder`
✅ UI shows results: Frontend displays subdomain data

## 🚨 Important Notes

1. **First scan downloads tools** - May take 5 mins
2. **Subsequent scans are faster** - Tools already installed
3. **Nuclei takes time** - 5-10 mins is normal for many URLs
4. **Scans are streamed** - Real-time updates to UI
5. **Data is cumulative** - Each scan adds to MongoDB

## 💡 Pro Tips

1. **Test with small domain first**: `example.com`
2. **Monitor server logs**: See detailed progress
3. **Use scan_id**: Track specific scans
4. **Schedule scans**: Use Celery for automation
5. **Check tools**: Run `python init_tools.py` if issues

---

**Need Help?**
- Run: `python test_setup.py` for diagnostics
- Check: `TOOLS_README.md` for detailed guide
- Review: Server logs for errors

**Ready to scan! 🎉**
