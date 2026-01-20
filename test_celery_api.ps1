# Test script for triggering background scans

# First login to get JWT token
$loginResponse = Invoke-RestMethod -Uri "http://localhost:5000/api/login" `
    -Method Post `
    -ContentType "application/json" `
    -Body '{"email":"your-email@example.com","password":"your-password"}' `
    -SessionVariable session

Write-Host "Login successful!"

# Trigger background scan
$scanResponse = Invoke-RestMethod -Uri "http://localhost:5000/api/trigger_background_scan" `
    -Method Post `
    -ContentType "application/json" `
    -Body '{"domain":"ds.study.iitm.ac.in"}' `
    -WebSession $session

Write-Host "Scan triggered!"
Write-Host "Task ID: $($scanResponse.task_id)"

# Check status
Start-Sleep -Seconds 5
$statusResponse = Invoke-RestMethod -Uri "http://localhost:5000/api/background_scan_status/$($scanResponse.task_id)" `
    -Method Get `
    -WebSession $session

Write-Host "Status: $($statusResponse.status)"
Write-Host ($statusResponse | ConvertTo-Json -Depth 10)
