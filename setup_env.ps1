# SwayZone Ops Environment Bootstrap Script
# Purpose: Automated environment setup for C2 deployments
# Usage: .\setup_env.ps1

param(
    [switch]$SkipDependencies = $false,
    [switch]$DevMode = $false
)

Write-Host "[!] SwayZone Ops Environment Bootstrap" -ForegroundColor Cyan
Write-Host "===========================================" -ForegroundColor Cyan

# 1. Directory Structure Setup
Write-Host "[+] Creating required directory structure..." -ForegroundColor Green
$directories = @(
    "data/grafana",
    "data/influxdb", 
    "data/ollama/models",
    "data/spiderfoot/cache",
    "logs",
    "migrations"
)

foreach ($dir in $directories) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
        Write-Host "  Created: $dir" -ForegroundColor Gray
    }
}

# 2. Environment Configuration
Write-Host "[+] Setting up environment configuration..." -ForegroundColor Green
if (-not (Test-Path ".env")) {
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host "  Created .env from .env.example" -ForegroundColor Gray
        Write-Host "  [!] Edit .env with your actual credentials" -ForegroundColor Yellow
    } else {
        Write-Host "  [!] .env.example not found, creating minimal .env" -ForegroundColor Yellow
        @"
# Discord Integration
DISCORD_WEBHOOK_URL=
DISCORD_BOT_TOKEN=

# Database Configuration  
DB_HOST=localhost
DB_PASSWORD=
DB_USER=watchtower_admin

# MCP Configuration
MCP_TOKEN=

# InfluxDB Telemetry
INFLUX_URL=http://localhost:8086
INFLUX_TOKEN=
INFLUX_ORG=watchtower
INFLUX_BUCKET=watchtower

# Ollama AI Configuration
OLLAMA_MODEL=dolphin-llama3:latest

# Google Gemini
GEMINI_API_KEY=
"@ | Out-File -FilePath ".env" -Encoding UTF8
    }
}

# 3. Database Schema Initialization
Write-Host "[+] Initializing database schemas..." -ForegroundColor Green
if (Test-Path "migrations/001_fix_sweeps_schema.sql") {
    Write-Host "  Migration schema available: migrations/001_fix_sweeps_schema.sql" -ForegroundColor Gray
    Write-Host "  [!] Run manually: psql -U watchtower_admin -d watchtower -f migrations/001_fix_sweeps_schema.sql" -ForegroundColor Yellow
}

# 4. Ollama Model Setup
Write-Host "[+] Checking Ollama model availability..." -ForegroundColor Green
try {
    $ollamaStatus = ollama list 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Ollama is running, models available:" -ForegroundColor Gray
        ollama list
    } else {
        Write-Host "  [!] Ollama not running or not installed" -ForegroundColor Yellow
        Write-Host "  Install: https://ollama.ai/download" -ForegroundColor Gray
    }
} catch {
    Write-Host "  [!] Ollama not available in PATH" -ForegroundColor Yellow
}

# 5. Git Submodule Check
Write-Host "[+] Checking Git submodules..." -ForegroundColor Green
$submodules = git submodule status 2>$null
if ($submodules) {
    Write-Host "  Submodules found:" -ForegroundColor Gray
    git submodule status
    Write-Host "  [!] Run: git submodule update --init --recursive" -ForegroundColor Yellow
} else {
    Write-Host "  No submodules configured" -ForegroundColor Gray
}

# 6. Pre-Push Hook Installation
Write-Host "[+] Installing pre-push validation hooks..." -ForegroundColor Green
$hookDir = ".git/hooks"
$prePushHook = "$hookDir/pre-push"

if (-not (Test-Path $prePushHook)) {
    @"
#!/bin/bash
# Pre-push validation hook for SwayZone Ops
# Enforces security checks before pushing to remote

echo "[!] Running pre-push validation..."

# Check for large files (>50MB)
echo "[+] Checking for large files..."
large_files=$(git rev-list --objects --all | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' | awk '/^blob/ {if ($3 > 52428800) print $2}')
if [ -n "$large_files" ]; then
    echo "[X] ERROR: Found files larger than 50MB:"
    echo "$large_files"
    exit 1
fi

# Basic credential pattern check
echo "[+] Checking for credential patterns..."
if git diff --cached --name-only | xargs grep -l "AIzaSy" 2>/dev/null; then
    echo "[X] ERROR: Potential Google API key found in staged files"
    exit 1
fi

if git diff --cached --name-only | xargs grep -l "AKIA[0-9A-Z]" 2>/dev/null; then
    echo "[X] ERROR: Potential AWS access key found in staged files"  
    exit 1
fi

echo "[+] Pre-push validation passed"
exit 0
"@ | Out-File -FilePath $prePushHook -Encoding UTF8
    
    # Make executable on Unix systems
    if ($IsLinux -or $IsMacOS) {
        chmod +x $prePushHook
    }
    
    Write-Host "  Installed pre-push hook" -ForegroundColor Gray
} else {
    Write-Host "  Pre-push hook already exists" -ForegroundColor Gray
}

Write-Host ""
Write-Host "[✓] Environment bootstrap complete" -ForegroundColor Green
Write-Host "[!] Next steps:" -ForegroundColor Yellow
Write-Host "  1. Edit .env with your actual credentials" -ForegroundColor Gray
Write-Host "  2. Run database migrations if needed" -ForegroundColor Gray  
Write-Host "  3. Start required services (InfluxDB, Grafana, Ollama)" -ForegroundColor Gray
Write-Host "  4. Install gitleaks for enhanced security: winget install gitleaks" -ForegroundColor Gray