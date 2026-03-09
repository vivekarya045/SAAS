<#
.SYNOPSIS
    Cystar Vulnerability Scanner — Docker Registry Push Script
    Builds, tags, and pushes all service images to GitHub Container Registry (ghcr.io)

.DESCRIPTION
    This script manages Docker image versioning and registry pushes.
    Images are tagged with both a specific version (v1.0.0) and :latest.
    Version is read from the VERSION file in the project root.

.PARAMETER Action
    What to do: "push" (build+tag+push), "login" (auth only), "build" (build+tag only), "list" (show current images)

.PARAMETER Version
    Override version instead of reading from VERSION file (e.g. "1.1.0")

.PARAMETER Service
    Push only a specific service: frontend, api-gateway, scanning-engine, processing

.EXAMPLE
    .\registry-push.ps1 login                          # First time: login to ghcr.io
    .\registry-push.ps1 push                            # Build + push all images with current VERSION
    .\registry-push.ps1 push -Version "1.1.0"           # Push with specific version
    .\registry-push.ps1 push -Service scanning-engine   # Push only scanning-engine
    .\registry-push.ps1 build                           # Build + tag only (no push)
    .\registry-push.ps1 list                            # Show all local cystar images
#>

param(
    [Parameter(Position = 0)]
    [ValidateSet("push", "login", "build", "list")]
    [string]$Action = "push",

    [string]$Version = "",
    [string]$Service = ""
)

# ══════════════════════════════════════════════════════════════════
# Configuration
# ══════════════════════════════════════════════════════════════════
$REGISTRY = "ghcr.io"
$GITHUB_USER = "omjee73"   # Your GitHub username (lowercase)
$PREFIX = "$REGISTRY/$GITHUB_USER"

# Service → build context mapping
$SERVICES = [ordered]@{
    "frontend"        = @{ Context = "./services/presentation";    Image = "cystar-frontend" }
    "api-gateway"     = @{ Context = "./services/api-gateway";     Image = "cystar-api-gateway" }
    "scanning-engine" = @{ Context = "./services/scanning-engine"; Image = "cystar-scanning-engine" }
    "processing"      = @{ Context = "./services/processing";      Image = "cystar-processing" }
}

# ══════════════════════════════════════════════════════════════════
# Helper Functions
# ══════════════════════════════════════════════════════════════════
function Write-Header($text) {
    Write-Host ""
    Write-Host ("=" * 60) -ForegroundColor Cyan
    Write-Host "  $text" -ForegroundColor Cyan
    Write-Host ("=" * 60) -ForegroundColor Cyan
}

function Write-Step($step, $text) {
    Write-Host "[$step] $text" -ForegroundColor Yellow
}

function Write-Ok($text) {
    Write-Host "  OK  $text" -ForegroundColor Green
}

function Write-Fail($text) {
    Write-Host "  FAIL  $text" -ForegroundColor Red
}

function Get-VersionFromFile {
    $versionFile = Join-Path $PSScriptRoot "VERSION"
    if (Test-Path $versionFile) {
        return (Get-Content $versionFile -Raw).Trim()
    }
    Write-Fail "VERSION file not found at $versionFile"
    exit 1
}

# ══════════════════════════════════════════════════════════════════
# Actions
# ══════════════════════════════════════════════════════════════════

# ── LOGIN ────────────────────────────────────────────────────────
if ($Action -eq "login") {
    Write-Header "Login to GitHub Container Registry"
    Write-Host ""
    Write-Host "You need a GitHub Personal Access Token (PAT) with 'write:packages' scope." -ForegroundColor White
    Write-Host "Create one at: https://github.com/settings/tokens/new" -ForegroundColor DarkGray
    Write-Host "  - Select scope: write:packages (and read:packages)" -ForegroundColor DarkGray
    Write-Host ""

    $token = Read-Host "Enter your GitHub PAT" -AsSecureString
    $plainToken = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($token)
    )

    $plainToken | docker login $REGISTRY -u $GITHUB_USER --password-stdin

    if ($LASTEXITCODE -eq 0) {
        Write-Ok "Logged in to $REGISTRY as $GITHUB_USER"
    } else {
        Write-Fail "Login failed. Check your PAT and try again."
        exit 1
    }
    exit 0
}

# ── LIST ─────────────────────────────────────────────────────────
if ($Action -eq "list") {
    Write-Header "Local Cystar Docker Images"
    docker images --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}\t{{.CreatedAt}}" | Select-String -Pattern "cystar|REPOSITORY"
    exit 0
}

# ── BUILD / PUSH ─────────────────────────────────────────────────
$ver = if ($Version) { $Version } else { Get-VersionFromFile }
$tag = "v$ver"

Write-Header "Cystar Docker Registry — $Action"
Write-Host "  Registry : $PREFIX" -ForegroundColor White
Write-Host "  Version  : $tag" -ForegroundColor White
Write-Host "  Tags     : $tag + latest" -ForegroundColor White

# Filter to specific service if requested
$targetServices = $SERVICES
if ($Service) {
    if (-not $SERVICES.Contains($Service)) {
        Write-Fail "Unknown service '$Service'. Available: $($SERVICES.Keys -join ', ')"
        exit 1
    }
    $targetServices = [ordered]@{ $Service = $SERVICES[$Service] }
}

$results = @()
$step = 0
$total = $targetServices.Count

foreach ($svcName in $targetServices.Keys) {
    $svc = $targetServices[$svcName]
    $step++
    $imageName = "$PREFIX/$($svc.Image)"

    Write-Header "[$step/$total] $svcName"

    # Build
    Write-Step "BUILD" "Building $($svc.Image) from $($svc.Context)..."

    $buildArgs = @("build", "-t", "${imageName}:${tag}", "-t", "${imageName}:latest")

    # Frontend needs VITE_API_URL build arg
    if ($svcName -eq "frontend") {
        $buildArgs += "--build-arg"
        $buildArgs += "VITE_API_URL=http://localhost:4000"
    }

    $buildArgs += $svc.Context
    & docker @buildArgs

    if ($LASTEXITCODE -ne 0) {
        Write-Fail "Build failed for $svcName"
        $results += [PSCustomObject]@{ Service = $svcName; Status = "BUILD FAILED" }
        continue
    }
    Write-Ok "Built ${imageName}:${tag}"

    # Push (only if action is "push")
    if ($Action -eq "push") {
        Write-Step "PUSH" "Pushing ${imageName}:${tag}..."
        docker push "${imageName}:${tag}"
        if ($LASTEXITCODE -ne 0) {
            Write-Fail "Push failed for ${imageName}:${tag}"
            $results += [PSCustomObject]@{ Service = $svcName; Status = "PUSH FAILED" }
            continue
        }

        Write-Step "PUSH" "Pushing ${imageName}:latest..."
        docker push "${imageName}:latest"
        if ($LASTEXITCODE -ne 0) {
            Write-Fail "Push failed for ${imageName}:latest"
            $results += [PSCustomObject]@{ Service = $svcName; Status = "LATEST PUSH FAILED" }
            continue
        }
        Write-Ok "Pushed ${imageName}:${tag} + :latest"
        $results += [PSCustomObject]@{ Service = $svcName; Status = "PUSHED  v${ver}" }
    } else {
        $results += [PSCustomObject]@{ Service = $svcName; Status = "BUILT  v${ver}" }
    }
}

# ── Summary ──────────────────────────────────────────────────────
Write-Header "Summary"
$results | Format-Table -AutoSize

if ($Action -eq "push") {
    Write-Host "Images available at:" -ForegroundColor White
    foreach ($svcName in $targetServices.Keys) {
        $img = $targetServices[$svcName].Image
        Write-Host "  $PREFIX/${img}:${tag}" -ForegroundColor Green
    }
    Write-Host ""
    Write-Host "To pull on another machine:" -ForegroundColor DarkGray
    Write-Host "  docker compose pull" -ForegroundColor DarkGray
    Write-Host "  docker compose up -d" -ForegroundColor DarkGray
}

# Update VERSION file if a new version was specified
if ($Version -and $Action -eq "push") {
    $Version | Set-Content (Join-Path $PSScriptRoot "VERSION") -NoNewline
    Write-Host ""
    Write-Ok "VERSION file updated to $Version"
}

Write-Host ""
