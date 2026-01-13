# Knockpy Stats Fix - Permanent Solution

## Problem
Knockpy scan statistics were showing "N/A", "No data", or "Unknown" for all fields instead of actual data like Subfinder scans showed. This was because:

1. **Missing Data Enrichment**: Knockpy was not using DNSx and HTTPx tools to enrich subdomain data
2. **Inconsistent Data Format**: Knockpy used different field names (`domain`) vs Subfinder (`subdomain`)
3. **No IP Resolution**: Knockpy results had no IP addresses
4. **No Technology Detection**: Knockpy had no web technology information
5. **No Status Codes**: HTTP/HTTPS response codes were missing

## Solution Overview
Made Knockpy use the **exact same enrichment pipeline** as Subfinder by adding DNSx + HTTPx integration to standardize data format.

## Changes Made

### Backend Changes

#### 1. `Backend/utils/knockpy_runner.py`
**Added DNSx + HTTPx enrichment functions:**

```python
def run_dnsx(subdomain):
    """Run DNSx to get DNS records (A records, hosts, etc.)"""
    # Executes DNSx tool to resolve IP addresses
    # Returns JSON with dnsx_a, dnsx_host, etc.

def run_httpx(subdomain):
    """Run HTTPx to get HTTP status, headers, TLS info, technology, etc."""
    # Executes HTTPx tool with TLS probing
    # Returns JSON with httpx_status_code, httpx_tls_*, httpx_tech, etc.
```

**Updated main scan function:**
```python
def run_knockpy_and_enhance_streaming(domain, collection, ...):
    for idx, entry in enumerate(results):
        subdomain = entry.get("domain")
        
        # 0. Ensure subdomain field exists for frontend compatibility
        if not entry.get("subdomain"):
            entry["subdomain"] = subdomain
        
        # 1. Run DNSx - Get IP addresses and DNS records
        dnsx_data = run_dnsx(subdomain)
        for k, v in dnsx_data.items():
            entry[f"dnsx_{k}"] = v
        
        # 2. Run HTTPx - Get status codes, TLS, technology
        httpx_data = run_httpx(subdomain)
        for k, v in httpx_data.items():
            if k == "tls" and isinstance(v, dict):
                for subk, subv in v.items():
                    entry[f"httpx_tls_{subk}"] = subv
            else:
                entry[f"httpx_{k}"] = v
        
        # 3. Add scan metadata
        entry["scan_id"] = scan_id
        entry["scanned_at"] = datetime.datetime.now(IST).isoformat()
        
        # Store and yield
        collection.update_one({"domain": subdomain}, {"$set": entry}, upsert=True)
        yield json.dumps(entry)
```

**Key improvements:**
- ✅ Uses same DNSx/HTTPx tools as Subfinder
- ✅ Stores data with identical field names (`httpx_status_code`, `dnsx_a`, etc.)
- ✅ **Adds "subdomain" field for frontend compatibility** (Knockpy uses "domain", Subfinder uses "subdomain")
- ✅ No hardcoding - dynamically maps all fields from tool output
- ✅ Error handling for tool failures

### Frontend Changes

#### 2. `Frontend/src/components/Statistics/ReconDashboard.tsx`

**Fixed "Unknown" subdomain display issue:**

The problem was that Knockpy stores subdomain names in the `domain` field, while Subfinder uses `subdomain`. This caused the frontend to show "Unknown" for all Knockpy results.

**Solution 1: Backend - Add subdomain field**
```python
# In knockpy_runner.py, ensure subdomain field exists
if not entry.get("subdomain"):
    entry["subdomain"] = subdomain
```

**Solution 2: Frontend - Data normalization**
```typescript
// Normalize data when fetching from API
const normalizedData = Array.isArray(result) 
  ? result.map(item => ({
      ...item,
      subdomain: item.subdomain || item.domain || 'Unknown'
    }))
  : [];
```

**Updated interface to support both formats:**
```typescript
interface SubdomainData {
  subdomain?: string;  // Subfinder uses this
  domain?: string;     // Knockpy uses this - ADDED
  httpx_status_code?: number;
  httpx_tls_issuer_cn?: string;
  dnsx_a?: string | string[];
  // ... rest of fields
}
```

**Updated data display logic:**
```typescript
// Certificate warnings
const domainName = item.subdomain || item.domain || 'Unknown';

// Export data
subdomain: item.subdomain || item.domain || '',

// Table display
{item.subdomain || item.domain || 'Unknown'}
```

**Key improvements:**
- ✅ Handles both `subdomain` (Subfinder) and `domain` (Knockpy) fields
- ✅ Consistent display regardless of scan type
- ✅ Proper fallbacks to prevent "Unknown" or "N/A" errors

## Data Flow Comparison

### Before Fix
```
Knockpy Scan → Raw subdomain list → MongoDB
                                      ↓
                                   No enrichment
                                      ↓
                Frontend sees: domain="example.com", (no other fields)
                                      ↓
                Stats show: "N/A", "Unknown", "No data"
```

### After Fix
```
Knockpy Scan → Raw subdomain list
                      ↓
                 Run DNSx (IP resolution)
                      ↓
                 Run HTTPx (Status, TLS, Tech)
                      ↓
                 Standardized fields added:
                 - dnsx_a (IPs)
                 - httpx_status_code
                 - httpx_tls_* (certificates)
                 - httpx_tech (technologies)
                 - httpx_title, httpx_port, etc.
                      ↓
                 MongoDB (fully enriched)
                      ↓
                 Frontend displays correct stats
```

## Fields Now Available in Knockpy Results

All the same fields as Subfinder:

- **DNS Data**: `dnsx_a`, `dnsx_host`, `dnsx_cname`, etc.
- **HTTP Data**: `httpx_status_code`, `httpx_title`, `httpx_url`, `httpx_port`
- **TLS Data**: `httpx_tls_issuer_cn`, `httpx_tls_not_after`, `httpx_tls_probe_status`
- **Technology**: `httpx_tech[]`, `httpx_webserver`
- **Metadata**: `scan_id`, `scanned_at`

## Why This Is a Permanent Fix

1. **No Hardcoding**: Uses actual tool output, not fake data
2. **Consistent Pipeline**: Both Subfinder and Knockpy now use the same enrichment process
3. **Tool-Based**: Leverages industry-standard tools (DNSx, HTTPx) from ProjectDiscovery
4. **Handles Both Formats**: Frontend gracefully handles both `subdomain` and `domain` fields
5. **Error Handling**: Graceful fallbacks if tools fail
6. **Scalable**: Easy to add more enrichment tools in the future

## Testing Instructions

1. **Run a Knockpy scan:**
   ```
   Navigate to dashboard → Select Knockpy scan → Enter domain → Start scan
   ```

2. **Go to Statistics page:**
   ```
   Click on Statistics/Scan Insights
   ```

3. **Verify all stats show real data:**
   - ✅ Total Subdomains: Shows actual count
   - ✅ Active Subdomains: Shows subdomains with HTTP responses
   - ✅ TLS Certificates: Shows HTTPS-enabled subdomains
   - ✅ Technology Distribution: Shows detected technologies (nginx, Apache, etc.)
   - ✅ Port Distribution: Shows open ports (443, 80, etc.)
   - ✅ Subdomain table shows:
     - Real IP addresses (not "N/A")
     - Status codes (200, 302, 404, etc.)
     - Titles
     - Technologies
     - TLS status (✓ or ✗)

## Additional Benefits

- **Unified Data Format**: Same database schema for both scan types
- **Better Analytics**: More accurate statistics and insights
- **Improved Comparisons**: Can compare Subfinder vs Knockpy results fairly
- **Future-Proof**: Easy to add more tools (Nuclei, etc.) to enrichment pipeline

## Dependencies
- **DNSx**: For DNS resolution (already in `Backend/tools/`)
- **HTTPx**: For HTTP probing (already in `Backend/tools/`)
- **pytz**: For timezone handling (add to requirements.txt if missing)

## Rollback (if needed)
To revert changes, the original commented-out code is preserved at the top of `knockpy_runner.py` (lines 1-193).

---

**Status**: ✅ **FIXED - Permanent solution without hardcoding**

Date: January 13, 2026
