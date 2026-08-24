Write-Host "[*] Sanitizing Port 50880..." -ForegroundColor Cyan
$pid_to_kill = (Get-NetTCPConnection -LocalPort 50880 -ErrorAction SilentlyContinue).OwningProcess
if ($pid_to_kill) { 
    Stop-Process -Id $pid_to_kill -Force 
    Write-Host "[+] Stale process neutralized." -ForegroundColor Green
}

Write-Host "[*] Ensuring Package Integrity..." -ForegroundColor Cyan
npm install -g @typingmind/mcp@latest | Out-Null

Write-Host "[*] Igniting MCP Runner..." -ForegroundColor Cyan
$env:PORT=50880
Start-Process powershell -NoNewWindow -ArgumentList "-Command `"& { npx -y @typingmind/mcp@latest GprGPmp5fUHJ0nohWU2wm }`""

Write-Host "[+] Cognitive Bridge Ignited on Port 50880. Awaiting Client Handshake." -ForegroundColor Green
