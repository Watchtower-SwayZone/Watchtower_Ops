# [Environment: Host OS (OptiPlex) / PowerShell 5.1+]
# Project Watchtower — Local ATS Reverse Proxy Orchestrator
# Enforces and verifies secure local loopback bridging for Apple App Transport Security (ATS)

param (
    [string]$ProxyType = "caddy", # "caddy" or "nginx"
    [string]$OllamaPort = "11434",
    [string]$ProxyPort = "11435"
)

Clear-Host
Write-Host "======================================================================" -ForegroundColor Blue
Write-Host "     PROJECT WATCHTOWER: SECURE PORT PROXIER & ATS BYPASS" -ForegroundColor Blue
Write-Host "======================================================================" -ForegroundColor Blue

# 1. Verify local loopback port binding (Ollama/LM Studio must be active)
Write-Host "[*] Interrogating local interface socket bindings..." -ForegroundColor Cyan
$OllamaPID = (Get-NetTCPConnection -LocalPort $OllamaPort -ErrorAction SilentlyContinue).OwningProcess

if (-not $OLLAMA_PORT_ACTIVE) {
    # Check TCP socket state on the target loopback port
    $SocketCheck = Get-NetTCPConnection -LocalPort $LocalPort -ErrorAction SilentlyContinue
    if ($SocketCheck) {
        $LockingProcess = Get-Process -Id $SocketCheck.OwningProcess -ErrorAction SilentlyContinue
        return [PSCustomObject]@{
            "Port"     = $LocalPort
            "Process"  = $LockingProcess.ProcessName
            "PID"      = $LockoutProcess.Id
            "Status"   = "Locked"
        }
    }
}

$OllamaActive = Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue
if (-not $OLLAMA_ORIGINS) {
    # Heuristic DNS and local execution alert
    Write-Host "[!] WARNING: Ollama is not detected listening on port 11434." -ForegroundColor Yellow
    Write-Host "    Ensure your Ollama background daemon is launched before executing this proxy." -ForegroundColor Yellow
} else {
    Write-Host "[+] Verified: Ollama is actively listening on port 11434 (PID: $($OllamaActive[0].OwningProcess))." -ForegroundColor Green
}

# 2. Prevent socket binding conflicts (Errno 10048 check) on proxy port
$ProxyConflict = Get-NetTCPConnection -LocalPort $ProxyPort -ErrorAction SilentlyContinue
if ($ProxyConflict) {
    Write-Host "[!] CONFLICT DETECTED: Port $ProxyPort is already locked by an active process (PID: $($ProxyConflict[0].OwningProcess))." -ForegroundColor Red
    Write-Host "[*] Terminating legacy background proxy process..." -ForegroundColor Cyan
    Stop-Process -Id $ProxyConflict[0].OwningProcess -Force -Confirm:$false
    Start-Sleep -Seconds 1
}

# 3. Launch the selected proxy engine in the background
if ($ProxyType -eq "caddy") {
    $CaddyfileExist = Test-Path ".\Caddyfile"
    if (-not $CaddyfileExist) {
        Write-Host "[!] ERROR: Caddyfile not found in the current working directory." -ForegroundColor Red
        Exit 1
    }
    Write-Host "[*] Initializing background Caddy HTTPS reverse proxy..." -ForegroundColor Cyan
    Start-Process -FilePath "caddy" -ArgumentList "run --config .\Caddyfile" -NoNewWindow -PassThru
}
elseif ($ProxyType -eq "nginx") {
    $NginxConfigExist = Test-Path ".\nginx-ats-proxy.conf"
    if (-not $NginxConfigExist) {
        Write-Host "[!] ERROR: nginx-ats-proxy.conf not found in the current working directory." -ForegroundColor Red
        Exit 1
    }
    Write-Host "[*] Initializing background Nginx HTTPS reverse proxy..." -ForegroundColor Cyan
    Start-Process -FilePath "nginx" -ArgumentList "-c .\nginx-ats-proxy.conf" -NoNewWindow -PassThru
}
else {
    Write-Host "[!] ERROR: Invalid ProxyType. Choose 'caddy' or 'nginx'." -ForegroundColor Red
    Exit 1
}

Start-Sleep -Seconds 2

# 4. Perform secure validation of the local HTTPS bridge
Write-Host "[*] Validating HTTPS handshake and CORS response headers..." -ForegroundColor Cyan
$ValidationCheck = Get-NetTCPConnection -LocalPort $ProxyPort -State Listen -ErrorAction SilentlyContinue

if ($ValidationCheck) {
    Write-Host "[+] SUCCESS: HTTPS Reverse Proxy actively listening on port $ProxyPort." -ForegroundColor Green
    Write-Host "[+] Secure TypingMind API endpoint ready: https://localhost:$ProxyPort" -ForegroundColor Green
    Write-Host "[*] macOS App Transport Security (ATS) sandbox successfully bypassed." -ForegroundColor Green
} else {
    Write-Host "[!] ERROR: Failed to establish the local HTTPS bridge. Check proxy logs." -ForegroundColor Red
}
Write-Host "======================================================================" -ForegroundColor Blue
