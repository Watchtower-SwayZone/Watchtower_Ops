<#
.SYNOPSIS
    SwayZone PM2 Daemon Sentinel Watchdog Script
.DESCRIPTION
    Monitors the active PM2 process list headlessly via JSON output ('pm2 jlist').
    If any process is offline (not 'online') or experiencing a crash loop (restart count increased),
    this script immediately dispatches a high-visibility alert to your Discord channel.
#>

$ScriptDir = "D:\SwayZone_Ops"
$StateFile = Join-Path $ScriptDir "swayzone_pm2_sentinel_state.json"

# 1. Resolve Discord Webhook URL
$WebhookUrl = [Environment]::GetEnvironmentVariable("SWAYZONE_WEBHOOK_URL", "Machine")
if (-not $WebhookUrl) { $WebhookUrl = $env:SWAYZONE_WEBHOOK_URL }

if (-not $WebhookUrl) {
    Write-Error "[FAIL] SWAYZONE_WEBHOOK_URL environment variable is not defined."
    Exit 1
}

Write-Host "[SYSTEM] Initializing PM2 Sentinel Watchdog..."

# 2. Capture PM2 state as JSON
try {
    # pm2 jlist returns a beautifully structured, raw JSON representation of all active processes
    $RawJson = pm2 jlist
    if (-not $RawJson) {
        Write-Error "[FAIL] PM2 returned empty process list."
        Exit 1
    }
    $Processes = ConvertFrom-Json ($RawJson -join "`n")
} catch {
    Write-Error "[FAIL] Failed to execute or parse 'pm2 jlist'. Exception: $_"
    Exit 1
}

# 3. Load historical state to track delta restarts
$HistoricalState = @{}
if (Test-Path $StateFile) {
    try {
        $HistoricalState = ConvertFrom-Json (Get-Content -Path $StateFile -Raw)
    } catch {
        Write-Warning "[WARN] Failed to read legacy sentinel state file. Resetting baseline..."
    }
}

$CurrentState = @{}
$Alerts = @()

# 4. Parse processes and assess health metrics
foreach ($Proc in $Processes) {
    $ProcName = $Proc.name
    $ProcId = $Proc.pm_id
    $Status = $Proc.pm2_env.status
    $Restarts = $Proc.pm2_env.restart_time # PM2 internal naming for restart count

    # Record current metrics for state locking
    $CurrentState[$ProcName] = @{
        status = $Status
        restarts = $Restarts
    }

    $LegacyMetrics = $HistoricalState.$ProcName
    $TriggerAlert = $false
    $IncidentReason = ""

    # Check for hard offline states
    if ($Status -ne "online") {
        $TriggerAlert = $true
        $IncidentReason = "Process status is degraded: '**$Status**'"
    }

    # Check for delta restart detection (crash loops)
    if ($LegacyMetrics -and ($Restarts -gt $LegacyMetrics.restarts)) {
        $TriggerAlert = $true
        $Delta = $Restarts - $LegacyMetrics.restarts
        $IncidentReason = "Process crash loop detected! Restarts jumped from **$($LegacyMetrics.restarts)** to **$Restarts** (+$Delta)"
    }

    if ($TriggerAlert) {
        $Alerts += @{
            name = "App Name: $ProcName (ID: $ProcId)"
            value = "⚠️ $IncidentReason`nStatus: ``$Status```nCumulative Restarts: **$Restarts**"
            inline = $false
        }
    }
}

# 5. Save active state to file
$CurrentState | ConvertTo-Json -Depth 5 | Out-File -FilePath $StateFile -Force

# 6. Dispatch Discord alerts if incidents are flagged
if ($Alerts.Count -gt 0) {
    Write-Host "[ALERT] Flags raised! Sending report to Discord..." -ForegroundColor Red

    # Embed Payload Schema
    $Embed = @{
        title = "🔴 SWAYZONE SENTINEL: DAEMON ANOMALY DETECTED"
        description = "Your local PM2 process sentinel has flagged degraded application states on your host."
        color = 16711680 # High-alert Red
        fields = $Alerts
        timestamp = (Get-Date -Format "yyyy-MM-ddTHH:mm:ssK")
        footer = @{
            text = "SwayZone Headless Sentinel"
        }
    }

    $BodyObject = @{
        username = "SwayZone Sentinel"
        embeds = @($Embed)
    }

    $Payload = ConvertTo-Json $BodyObject -Depth 5

    try {
        $Response = Invoke-RestMethod -Uri $WebhookUrl -Method Post -Body $Payload -ContentType "application/json"
        Write-Host "[SUCCESS] Alert dispatched." -ForegroundColor Green
    } catch {
        Write-Error "[FAIL] Webhook transfer failed. Exception: $_"
    }
} else {
    Write-Host "[NOMINAL] All background daemons are online. Uptime accumulating normally." -ForegroundColor Green
}
