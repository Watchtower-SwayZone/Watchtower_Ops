# [ENVIRONMENT: Host OS (OptiPlex) / Elevated PowerShell (Run as Administrator)]
# PROJECT WATCHTOWER: MCP WATCHDOG SERVICE DEPLOYMENT
# Registers mcp_watchdog_daemon.ps1 as a persistent Windows Service via NSSM.

$ServiceName = "Watchtower_MCP_Watchdog"
$NssmPath    = "D:\Watchtower_Ops\bin\nssm.exe"
$ScriptPath  = "D:\Watchtower_Ops\mcp_watchdog_daemon.ps1"
$LogPath     = "D:\Watchtower_Ops\logs\watchdog_service.log"

Write-Host "[*] Initializing Watchdog Service Deployment..." -ForegroundColor Cyan

# 0. Ensure logs directory exists
$LogDir = Split-Path $LogPath
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
    Write-Host "[+] Created logs directory: $LogDir" -ForegroundColor DarkGray
}

# 1. Verification: Ensure NSSM and Watchdog script are present
if (-not (Test-Path $NssmPath)) {
    Write-Error "[!] FATAL: nssm.exe not found at $NssmPath."
    Write-Host "[*] Download NSSM from https://nssm.cc/download and place in D:\Watchtower_Ops\bin\" -ForegroundColor Yellow
    exit 1
}
if (-not (Test-Path $ScriptPath)) {
    Write-Error "[!] FATAL: Watchdog daemon script not found at $ScriptPath."
    exit 1
}

Write-Host "[+] Prerequisites verified. Registering service..." -ForegroundColor Green

# 2. Remove existing service registration if present
$Existing = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($Existing) {
    Write-Warning "[!] Existing service found. Removing for clean re-registration..."
    & $NssmPath stop $ServiceName
    & $NssmPath remove $ServiceName confirm
}

# 3. Register the Service using NSSM
& $NssmPath install $ServiceName "C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe" `
    "-ExecutionPolicy Bypass -NoProfile -File `"$ScriptPath`""

# 4. Configure Service Parameters for Stability
Write-Host "[*] Configuring service metadata and recovery policies..." -ForegroundColor Yellow
& $NssmPath set $ServiceName AppDirectory   "D:\Watchtower_Ops"
& $NssmPath set $ServiceName Description    "Project Watchtower: Scavenges orphaned MCP browser trees and mitigates CPU spikes."
& $NssmPath set $ServiceName Start          SERVICE_AUTO_START
& $NssmPath set $ServiceName AppPriority    ABOVE_NORMAL_PRIORITY_CLASS

# 5. Redirect Service Logs for Debugging
& $NssmPath set $ServiceName AppStdout $LogPath
& $NssmPath set $ServiceName AppStderr $LogPath

# 6. Pass InfluxDB env vars into the service environment
if ($env:INFLUX_TOKEN) {
    & $NssmPath set $ServiceName AppEnvironmentExtra `
        "INFLUX_TOKEN=$env:INFLUX_TOKEN" `
        "INFLUX_ORG=$env:INFLUX_ORG" `
        "INFLUX_BUCKET=$env:INFLUX_BUCKET"
    Write-Host "[+] InfluxDB telemetry credentials injected into service environment." -ForegroundColor DarkGray
} else {
    Write-Warning "[!] INFLUX_TOKEN not set. Watchdog will run without telemetry push."
}

# 7. Bootstrap the Service
Write-Host "[+] Service registered. Starting $ServiceName..." -ForegroundColor Green
Start-Service -Name $ServiceName

$Status = (Get-Service -Name $ServiceName).Status
Write-Host "[+] Service status: $Status" -ForegroundColor Cyan

# --- DASHBOARD TELEMETRY ---
if ($env:INFLUX_TOKEN) {
    $Timestamp = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() * 1000000
    $Body = "security_audit,node=optiplex_c2,check=watchdog_deploy service_status=1,deployed=1 $Timestamp"
    try {
        Invoke-RestMethod -Method Post `
            -Uri "http://localhost:8086/api/v2/write?org=$env:INFLUX_ORG&bucket=$env:INFLUX_BUCKET&precision=ns" `
            -Headers @{ "Authorization" = "Token $env:INFLUX_TOKEN" } `
            -Body $Body -ErrorAction Stop
        Write-Host "[+] Deployment telemetry streamed to InfluxDB." -ForegroundColor DarkGray
    } catch {
        Write-Warning "[Telemetry] InfluxDB write failed: $_"
    }
}

Write-Host "`n[+] Watchtower MCP Watchdog Service deployed and active." -ForegroundColor Green
Write-Host "    Logs: $LogPath" -ForegroundColor DarkGray
