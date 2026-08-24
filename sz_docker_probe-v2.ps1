# [ENVIRONMENT: Windows PowerShell 5.1+ / Core]
# [PATH: D:\SwayZone_Ops\sz_docker_probe.ps1]
# [ROLE: DOCKER BRIDGE TELEMETRY PROBE & WEBSOCKET MONITOR (v2)]

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "======================================================" -ForegroundColor Cyan
Write-Host " [#] SWAYZONE AUDIT: DOCKER BRIDGE SOCKET PROBE (v2)" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan

# Step 1: Check if Docker service is running
Write-Host "[*] Auditing Docker daemon status..." -ForegroundColor Yellow
$DockerCheck = docker ps -q 2>$null
if ($null -eq $DockerCheck) {
    Write-Host "[-] ERROR: Docker daemon is unreachable or WSL backend is stopped." -ForegroundColor Red
    exit 1
}
Write-Host "[+] Docker daemon is responsive." -ForegroundColor Green

# Step 2: Audit containers in the SwayZone stack with PowerShell-side filtering
Write-Host "`n[*] Auditing active containers in the SwayZone namespace..." -ForegroundColor Yellow
$Containers = docker ps --format "{{.Names}} [{{.Status}}]"
$SwayZoneContainers = $Containers | Where-Object { $_ -match "swayzone_" }

if (-not $SwayZoneContainers) {
    Write-Host "[-] WARNING: No active SwayZone containers identified." -ForegroundColor Red
} else {
    $SwayZoneContainers | ForEach-Object { Write-Host "  [+] Container: $_" -ForegroundColor Gray }
}

# Step 3: Probe internal network route (swayzone_ops_default) - PURGED LEGACY -T FLAG
Write-Host "`n[*] Probing internal bridge network routing..." -ForegroundColor Yellow
# We omit -T as native 'docker exec' does not support it, and omit -t to run in non-interactive batch mode
$BridgeCheck = docker exec swayzone_api_listener ping -c 3 swayzone_c2_isolated 2>&1
if ($LastExitCode -eq 0) {
    Write-Host "[+] SUCCESS: Internal bridge routing is NOMINAL. Sockets are communicating." -ForegroundColor Green
} else {
    Write-Host "[-] ERROR: Internal bridge handshake failed or ping tool missing in container." -ForegroundColor Red
    Write-Host "    Container Output: $BridgeCheck" -ForegroundColor DarkGray
}

# Step 4: Audit Streamlit local port binding (Port 8501)
Write-Host "`n[*] Checking local Streamlit port mapping (Port 8501)..." -ForegroundColor Yellow
$Port8501 = Get-NetTCPConnection -LocalPort 8501 -ErrorAction SilentlyContinue | Select-Object -First 1
if ($Port8501) {
    Write-Host "[+] Streamlit HUD Port 8501 is OPEN. Bound to Process ID: $($Port8501.OwningProcess)" -ForegroundColor Green
} else {
    Write-Host "[-] WARNING: Port 8501 is CLOSED. Dashboard UI may be cold-stalled." -ForegroundColor Red
}

Write-Host "`n======================================================" -ForegroundColor Cyan
Write-Host " [+] SWAYZONE SOCKET RECONNAISSANCE COMPLETE" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
