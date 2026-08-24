# [ENVIRONMENT: Windows PowerShell 5.1+ / Core]
# [PATH: D:\SwayZone_Ops\sz_ollama_watcher.ps1]
# [ROLE: SYSTEM SERVICE WATCHDOG & REAL-TIME DISCORD WEBHOOK MONITOR (v3)]

$WorkspaceRoot = "D:\SwayZone_Ops"
$WEBHOOK_URL = "https://discord.com/api/webhooks/1539627672538316870/ayODmSdGTaAzpi0cGSpxTmdCtHXNbQCJ_jfn2bIUOSg886kFufYsU9cySbqWG3keJpsQ"

# Hardcode the OLLAMA_MODELS environment variable to prevent SYSTEM profile amnesia (Failure Mode A)
$env:OLLAMA_MODELS = "C:\Users\Lance\.ollama\models"

# Clean ASCII headers for command terminal
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host " [#] SWAYZONE COMMAND CENTER: OLLAMA DAEMON WATCHDOG" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "[*] Active Monitoring initialized. Checking Port 11434..." -ForegroundColor Yellow

# Helper function to send high-fidelity Discord Alerts
function Send-DiscordAlert {
    param (
        [string]$Status,
        [string]$Message,
        [int]$Color
    )
    
    $Timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
    
    $Payload = @{
        username = "SwayZone Watchdog Engine"
        avatar_url = "https://raw.githubusercontent.com/wonderwhy-er/DesktopCommanderMCP/main/icon.png"
        embeds = @(
            @{
                title = "🤖 System Watchdog: Ollama Service Status"
                description = "### 📡 SYSTEM SECURITY ALIGNMENT DETECTED`n`n**Status:** ``$Status```n**Telemetry Notice:**`n$Message"
                color = $Color
                timestamp = $Timestamp
                footer = @{
                    text = "OptiPlex 3050 Node | Sovereign Watchdog Subsystem"
                    icon_url = "https://cdn.jsdelivr.net/npm/simple-icons@v7/icons/knowledgebase.svg"
                }
            }
        )
    } | ConvertTo-Json -Depth 4 -Compress

    $Bytes = [System.Text.Encoding]::UTF8.GetBytes($Payload)
    
    try {
        # Using modern native Invoke-RestMethod for JSON payloads
        $null = Invoke-RestMethod -Uri $WEBHOOK_URL -Method Post -Body $Bytes -ContentType "application/json"
    } catch {
        Write-Error "[-] Failed to dispatch Watchdog Discord alert: $_"
    }
}

# Infinite watch loop with 30-second heartbeats
$ServiceIsDown = $false

while ($true) {
    # 1. Inspect socket binding for Port 11434 via Get-NetTCPConnection
    $ActiveConnection = Get-NetTCPConnection -LocalPort 11434 -ErrorAction SilentlyContinue
    
    # 2. Interrogate running processes using direct CIM schema checks
    $ActiveProcess = Get-CimInstance -ClassName Win32_Process -Filter "Name = 'ollama.exe' or Name = 'ollama_app.exe'" -ErrorAction SilentlyContinue

    if (-not $ActiveConnection -or -not $ActiveProcess) {
        Write-Host "[-] WARNING: Ollama API port or process is offline!" -ForegroundColor Red
        
        if ($ServiceIsDown -eq $false) {
            # Dispatch warning alert to Discord C2
            Send-DiscordAlert -Status "CRITICAL FAILURE" -Message "⚠️ **Ollama Daemon Offline**`n`nLoopback connection to port `11434` failed or `ollama.exe` background thread has dropped. Initiating automatic system service recovery...`n`n*SYSTEM Environment variable applied:*`n```OLLAMA_MODELS = C:\Users\Lance\.ollama\models```" -Color 16711680 # Red
            $ServiceIsDown = $true
        }

        # 3. Execution Recovery Loop: Terminate zombie instances and restart
        Write-Host "[*] Purging zombie threads and re-launching daemon..." -ForegroundColor Yellow
        Stop-Process -Name "ollama" -Force -ErrorAction SilentlyContinue
        Stop-Process -Name "ollama_app" -Force -ErrorAction SilentlyContinue
        
        # Start Ollama serve bare-metal natively, preserving environment block
        Start-Process -FilePath "ollama" -ArgumentList "serve" -NoNewWindow
        
        # Let thread bind to interfaces
        Start-Sleep -Seconds 10
    } else {
        if ($ServiceIsDown -eq $true) {
            Write-Host "[+] SUCCESS: Ollama service has recovered!" -ForegroundColor Green
            # Dispatch recovery alert to Discord C2
            Send-DiscordAlert -Status "RECOVERED / NOMINAL" -Message "🟢 **Ollama Daemon Recovered**`n`nLoopback connection to port `11434` successfully bound. Active process initialized at PID: $($ActiveProcess.ProcessId[0]). Cognitive intelligence link restored." -Color 65280 # Green
            $ServiceIsDown = $false
        }
        Write-Host "[+] Ollama Heartbeat: Normal. Active Process PID: $($ActiveProcess.ProcessId[0])" -ForegroundColor Green
    }

    # Flush memory cache inside the while loop to prevent heap bloat on i5-7500T
    [System.GC]::Collect()

    # Rest for 30 seconds to prevent CPU thrashing
    Start-Sleep -Seconds 30
}
