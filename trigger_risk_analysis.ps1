# PowerShell script to manually trigger risk analysis for a scan

param(
    [string]$ScanId,
    [string]$Token
)

# If no scan ID provided, get the latest scan
if (-not $ScanId) {
    Write-Host "🔍 Fetching latest scan..." -ForegroundColor Cyan
    
    # Get latest scan from API (requires token)
    if (-not $Token) {
        Write-Host "❌ Error: Please provide authentication token" -ForegroundColor Red
        Write-Host "Usage: .\trigger_risk_analysis.ps1 -Token 'your_jwt_token' [-ScanId 'scan_id']" -ForegroundColor Yellow
        exit 1
    }
    
    try {
        $headers = @{
            "Authorization" = "Bearer $Token"
            "Content-Type" = "application/json"
        }
        
        $scanResponse = Invoke-RestMethod -Uri "http://localhost:5000/api/scans-json?limit=1" -Headers $headers
        $ScanId = $scanResponse.scans[0]._id
        Write-Host "✅ Latest scan ID: $ScanId" -ForegroundColor Green
    }
    catch {
        Write-Host "❌ Error fetching scans: $($_.Exception.Message)" -ForegroundColor Red
        exit 1
    }
}

# Trigger risk analysis
Write-Host "`n🚀 Triggering risk analysis for scan: $ScanId" -ForegroundColor Cyan

try {
    $headers = @{
        "Authorization" = "Bearer $Token"
        "Content-Type" = "application/json"
    }
    
    $response = Invoke-RestMethod -Uri "http://localhost:5000/api/trigger-risk-analysis/$ScanId" `
        -Method Post `
        -Headers $headers
    
    Write-Host "✅ Risk analysis triggered successfully!" -ForegroundColor Green
    Write-Host "   Task ID: $($response.task_id)" -ForegroundColor Yellow
    Write-Host "`n⏳ Analyzing subdomains with Ollama (this may take a few minutes)..." -ForegroundColor Cyan
    Write-Host "   Refresh your browser to see results once complete" -ForegroundColor Yellow
}
catch {
    Write-Host "❌ Error: $($_.Exception.Message)" -ForegroundColor Red
    if ($_.ErrorDetails) {
        Write-Host "   Details: $($_.ErrorDetails.Message)" -ForegroundColor Red
    }
    exit 1
}
