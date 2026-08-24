param()

Write-Host "[*] Initializing SwayZone Command Center..." -ForegroundColor Cyan
Set-Location -Path "D:\SwayZone_Ops"

if (-not (Test-Path ".env")) {
    Write-Host "[!] CRITICAL: .env file missing." -ForegroundColor Red
    exit 1
}

Write-Host "[*] Igniting SwayZone Containerized Infrastructure..." -ForegroundColor Cyan
docker compose up -d

if ($LASTEXITCODE -ne 0) {
    Write-Host "[!] CATASTROPHIC FAILURE: Container engine room returned error code $LASTEXITCODE." -ForegroundColor Red
    Write-Host "[!] Mitigation required: Run 'wsl --shutdown' and restart Docker Desktop." -ForegroundColor Yellow
    exit $LASTEXITCODE
}

Start-Sleep -Seconds 2

Write-Host "
[+] SwayZone Operational Status:" -ForegroundColor Green
docker ps --filter "name=swayzone"

Write-Host "
[+] Active Infrastructure Endpoints:" -ForegroundColor Cyan
Write-Host "    - C2 Discord Bot:      Online (exocortex#1645)"
Write-Host "    - JSON-RPC Bridge:     http://127.0.0.1:8001/rpc"
Write-Host "    - Streamlit Dashboard: http://localhost:8501"