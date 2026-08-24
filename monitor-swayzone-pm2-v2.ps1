<#
.SYNOPSIS
    SwayZone PM2 Daemon Sentinel Watchdog Script (v2 with ANSI fixes)
.DESCRIPTION
    Monitors the active PM2 process list headlessly via JSON output ('pm2 jlist').
    If any process is offline (not 'online') or experiencing a crash loop (restart count increased),
    this script immediately dispatches a high-visibility alert to your Discord channel.
#>

$ScriptDir = "D:\SwayZone_Ops"
$StateFile = Join-Path $ScriptDir "swayzone_pm2_sentinel_state.json"

# Ensure target directory exists
if (-not (Test-Path $ScriptDir)) {
    New-Item -ItemType Directory -Path $ScriptDir -Force | Out-Null
}

### 1. Resolve Discord Webhook URL
$WebhookUrl = [Environment]::GetEnvironmentVariable("SWAYZONE_WEBHOOK_URL", "Machine")
if (-not $WebhookUrl) {
    $WebhookUrl = $env:SWAYZONE_WEBHOOK_URL
}

if (-not $WebhookUrl) {
    Write-Error "[FAIL] SWAYZONE_WEBHOOK_URL environment variable is not defined."
    Exit 1
}

Write-Host "[SYSTEM] Initializing PM2 Sentinel Watchdog..."

### 2. Capture PM2 state as JSON
try {
    # pm2 jlist returns a beautifully structured, raw JSON representation of all active processes
    $RawJson = pm2 jlist
    if (-not $RawJson) {
        Write-Error "[FAIL] PM2 returned empty process list."
        Exit 1
    }
    # Clean output to ensure valid JSON parsing
    $JsonString = $RawJson -join "`n"
    $Processes = ConvertFrom-Json $JsonString
} catch {
    Write-Error "[FAIL] Failed to execute or parse 'pm2 jlist'. Exception: $_"
    Exit 1
}

### 3. Load historical state to track delta restarts
$HistoricalState = $null
if (Test-Path $StateFile) {
    try {
        $HistoricalState = ConvertFrom-Json (Get-Content -Path $StateFile -Raw)
    } catch {
        Write-Warning "[WARN] Failed to read legacy sentinel state file. Resetting baseline..."
    }
}

$CurrentState = @{}
$Alerts = @()

### 4. Parse processes and assess health metrics
foreach ($Proc in $Processes) {
    $ProcName = $Proc.name
    $ProcId = $Proc.pm_id
    $Status = $Proc.pm2_env.status
    $Restarts = $Proc.pm2_env.restart_time # PM2 internal naming for restart count

    # Save active metrics to persistent hash
    $CurrentState[$ProcName] = @{
        pm_id        = $ProcId
        status       = $Status
        restart_time = $Restarts
    }

    # Fetch previous run metrics for comparison using robust dynamic property expansion
    $PrevRestarts = 0
    if ($null -ne $HistoricalState -and $HistoricalState.PSObject.Properties[$ProcName]) {
        $PrevProc = $HistoricalState."$ProcName"
        $PrevRestarts = $PrevProc.restart_time
    }

    $RestartDelta = $Restarts - $PrevRestarts

    # Evaluate health anomalies
    $IssueDetected = $false
    $IncidentReasons = @()

    if ($Status -ne "online") {
        $IssueDetected = $true
        $IncidentReasons += "Process status is degraded ('$Status')"
    }

    if ($RestartDelta -gt 0) {
        $IssueDetected = $true
        $IncidentReasons += "Process crashed and restarted (Restart count increased by $RestartDelta, Total: $Restarts)"
    }

    if ($IssueDetected) {
        $Alerts += [PSCustomObject]@{
            Name     = $ProcName
            Id       = $ProcId
            Status   = $Status
            Restarts = $Restarts
            Delta    = $RestartDelta
            Reasons  = $IncidentReasons -join ", "
        }
    }
}

### 5. Save active state to file
$CurrentState | ConvertTo-Json -Depth 5 | Out-File -FilePath $StateFile -Force

### 6. Dispatch Discord alerts if incidents are flagged
if ($Alerts.Count -gt 0) {
    Write-Host "[ALERT] Flags raised! Sending report to Discord..." -ForegroundColor Red

    # Compile Discord Embed JSON natively using safe ASCII characters to avoid ANSI encoding issues
    $EmbedFields = @()
    foreach ($Alert in $Alerts) {
        $EmbedFields += @{
            name  = "Daemon: " + $Alert.Name + " (ID: " + $Alert.Id + ")"
            value = "Status: " + $Alert.Status + "`nRestarts (Delta): " + $Alert.Restarts + " (+" + $Alert.Delta + ")`nDetails: " + $Alert.Reasons
            inline = $false
        }
    }

    $PayloadObj = @{
        username   = "SwayZone PM2 Watchdog"
        avatar_url = "https://images.unsplash.com/photo-1518770660439-4636190af475"
        embeds     = @(
            @{
                title       = "[!] SWAYZONE SENTINEL: DAEMON ANOMALY DETECTED"
                description = "The background PM2 process monitor detected thread dropouts or crash loops on your OptiPlex host."
                color       = 16711680 # Red
                fields      = $EmbedFields
                footer      = @{
                    text = "SwayZone APM Sentinel | Local Time: " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss")
                }
            }
        )
    }

    $Payload = ConvertTo-Json $PayloadObj -Depth 5

    try {
        Invoke-RestMethod -Uri $WebhookUrl -Method Post -Body $Payload -ContentType "application/json"
        Write-Host "[SUCCESS] Telemetry report successfully dispatched to Discord!" -ForegroundColor Green
    } catch {
        Write-Error "[FAIL] Failed to dispatch payload to Discord. Exception: $_"
    }
} else {
    Write-Host "[NOMINAL] All background daemons are online. Uptime accumulating normally." -ForegroundColor Green
}
