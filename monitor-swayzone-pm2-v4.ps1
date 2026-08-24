<#
.SYNOPSIS
SwayZone PM2 Process Watchdog Sentinel v4
.DESCRIPTION
Programmatically monitors headless background processes managed by PM2, caching historical state to track sudden crash loops or state transitions, and dispatching rich system alerts directly to Discord. Now featuring self-querying Task Scheduler heartbeat monitoring.
#>
$ErrorActionPreference = "Stop"

### File definitions
$OpsDir = "D:\SwayZone_Ops"
$StateFile = Join-Path $OpsDir "swayzone_pm2_sentinel_state.json"
$WebhookUrl = $env:SWAYZONE_WEBHOOK_URL

Write-Host "[SYSTEM] Initializing PM2 Sentinel Watchdog v4..."

### Fetch active process list from PM2
try {
    $RawJson = pm2 jlist | Out-String
    if ([string]::IsNullOrEmpty($RawJson)) {
        throw "PM2 returned an empty process list."
    }
} catch {
    Write-Error "[FAIL] Failed to execute 'pm2 jlist'. Ensure PM2 is installed and running."
    exit 1
}

### Sanitize JSON using inline Python to eliminate case-insensitive duplicate keys (e.g. username vs USERNAME)
$PythonSanitizeCode = @'
import sys, json
def clean(obj):
    if isinstance(obj, dict):
        res = {}
        for k, v in obj.items():
            kl = k.lower()
            if kl not in res:
                res[kl] = clean(v)
        return res
    elif isinstance(obj, list):
        return [clean(x) for x in obj]
    return obj
try:
    data = json.loads(sys.stdin.read())
    print(json.dumps(clean(data)))
except Exception as e:
    sys.stderr.write(str(e))
    sys.exit(1)
'@

try {
    # Pipe raw JSON to python for sanitization
    $SanitizedJson = $RawJson | python -c $PythonSanitizeCode
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrEmpty($SanitizedJson)) {
        throw "Python JSON sanitization failed."
    }
    $Processes = ConvertFrom-Json $SanitizedJson
} catch {
    Write-Error "[FAIL] Failed to sanitize and parse PM2 JSON. Error: $_"
    exit 1
}

### Load historical state
$HistoricalState = @{}
if (Test-Path $StateFile) {
    try {
        $HistoricalState = ConvertFrom-Json (Get-Content -Path $StateFile -Raw)
    } catch {
        Write-Host "[WARNING] Failed to load historical state. Rebuilding..." -ForegroundColor Yellow
    }
}

### Query Task Scheduler Metadata for the Heartbeat
$TaskName = "SwayZone_PM2_Sentinel"
$NextRun = "N/A"
$LastResult = "N/A"
$TaskState = "Unknown"

try {
    $Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($Task) {
        $TaskInfo = $Task | Get-ScheduledTaskInfo
        $TaskState = $Task.State
        $NextRun = if ($TaskInfo.NextRunTime) { $TaskInfo.NextRunTime.ToString("yyyy-MM-dd HH:mm:ss") } else { "Indefinite" }
        $LastResult = $TaskInfo.LastTaskResult
    }
} catch {
    Write-Host "[WARNING] Failed to query Scheduled Task metadata." -ForegroundColor Yellow
}

$Alerts = @()
$CurrentState = @{}

foreach ($Proc in $Processes) {
    $ProcName = $Proc.name
    $Status = $Proc.pm2_env.status
    $RestartCount = [int]$Proc.pm2_env.restart_time
    $Cpu = $Proc.monit.cpu
    $MemBytes = $Proc.monit.memory
    $MemMb = [Math]::Round($MemBytes / 1MB, 1)

    # Capture current state for persistence
    $CurrentState[$ProcName] = @{
        status = $Status
        restarts = $RestartCount
    }

    # Evaluate state changes
    $Historical = $HistoricalState."$ProcName"
    if ($Historical) {
        $PrevStatus = $Historical.status
        $PrevRestarts = [int]$Historical.restarts

        if ($Status -ne "online") {
            $Alerts += "[!] Daemon '$ProcName' is currently $Status (CPU: $Cpu%, MEM: $MemMb MB)"
        } elseif ($Status -ne $PrevStatus) {
            $Alerts += "[!] Daemon '$ProcName' transitioned state: $PrevStatus -> $Status"
        }

        if ($RestartCount -gt $PrevRestarts) {
            $Delta = $RestartCount - $PrevRestarts
            $Alerts += "[CRITICAL] Daemon '$ProcName' crashed/restarted! Delta: +$Delta (Total Restarts: $RestartCount)"
        }
    } else {
        # First-time baselining
        if ($Status -ne "online") {
            $Alerts += "[!] Daemon '$ProcName' is offline on initial baseline check ($Status)"
        }
    }
}

### Save updated state to local JSON file
$CurrentState | ConvertTo-Json -Depth 5 | Out-File -FilePath $StateFile -Force

### Process active alerts
if ($Alerts.Count -gt 0) {
    Write-Host "[ALERT] Anomalies detected in background daemons! Preparing Discord dispatch..." -ForegroundColor Red

    if ($WebhookUrl) {
        $Description = "The PM2 Sentinel Watchdog has intercepted the following runtime anomalies:`n`n"
        foreach ($Alert in $Alerts) {
            $Description += "* $Alert`n"
        }

        $Payload = [PSCustomObject]@{
            embeds = @(
                [PSCustomObject]@{
                    title = "[!] SWAYZONE SENTINEL: DAEMON ANOMALY DETECTED"
                    color = 16711680 # High-contrast Red
                    description = $Description
                    fields = @(
                        [PSCustomObject]@{
                            name = "Sentinel Heartbeat Status"
                            value = "````nTask State: $TaskState`nNext Run:   $NextRun`nLast Code:  $LastResult`n```"
                            inline = $false
                        }
                    )
                    timestamp = (Get-Date -Format "yyyy-MM-ddTHH:mm:ssZ")
                }
            )
        }

        try {
            $JsonPayload = $Payload | ConvertTo-Json -Depth 10
            Invoke-RestMethod -Uri $WebhookUrl -Method Post -Body $JsonPayload -ContentType "application/json"
            Write-Host "[SUCCESS] Discord notification successfully dispatched!" -ForegroundColor Green
        } catch {
            Write-Warning "[WARNING] Failed to post alert payload to Discord gateway: $_"
        }
    } else {
        Write-Warning "[WARNING] SWAYZONE_WEBHOOK_URL environment variable is not defined. Skipping Discord dispatch."
    }
} else {
    Write-Host "[NOMINAL] All PM2 processes are online. Uptime accumulating normally." -ForegroundColor Green
    
    # Optionally, dispatch a green status heartbeat card once a day, or keep it quiet to avoid spam.
    # For now, we update local host logs silently.
}
