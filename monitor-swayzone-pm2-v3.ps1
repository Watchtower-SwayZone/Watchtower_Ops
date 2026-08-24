<#
.SYNOPSIS
    SwayZone PM2 Process Watchdog Sentinel v3
.DESCRIPTION
    Programmatically monitors headless background processes managed by PM2,
    caching historical state to track sudden crash loops or state transitions,
    and dispatching rich system alerts directly to Discord.
#>
$ErrorActionPreference = "Stop"

# File definitions
$OpsDir = "D:\SwayZone_Ops"
$StateFile = Join-Path $OpsDir "swayzone_pm2_sentinel_state.json"
$WebhookUrl = $env:SWAYZONE_WEBHOOK_URL

Write-Host "[SYSTEM] Initializing PM2 Sentinel Watchdog v3..."

# Fetch active process list from PM2
try {
    $RawJson = pm2 jlist | Out-String
    if ([string]::IsNullOrEmpty($RawJson)) {
        throw "PM2 returned an empty process list."
    }
} catch {
    Write-Error "[FAIL] Failed to execute 'pm2 jlist'. Ensure PM2 is installed and running."
    exit 1
}

# Sanitize JSON using inline Python to eliminate case-insensitive duplicate keys (e.g. username vs USERNAME)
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

# Load historical state
$HistoricalState = @{}
if (Test-Path $StateFile) {
    try {
        $HistoricalState = ConvertFrom-Json (Get-Content -Path $StateFile -Raw)
    } catch {
        Write-Host "[WARNING] Failed to load historical state. Rebuilding..." -ForegroundColor Yellow
    }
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

    # Save current state
    $CurrentState[$ProcName] = @{
        status = $Status
        restart_count = $RestartCount
    }

    # Evaluate against historical state
    $HasHistory = $false
    if ($HistoricalState -is [System.Collections.IDictionary]) {
        $HasHistory = $HistoricalState.ContainsKey($ProcName)
    } elseif ($HistoricalState -is [PSCustomObject]) {
        $HasHistory = $HistoricalState.PSObject.Properties[$ProcName] -ne $null
    }

    if ($HasHistory) {
        $Hist = $null
        if ($HistoricalState -is [System.Collections.IDictionary]) {
            $Hist = $HistoricalState[$ProcName]
        } else {
            $Hist = $HistoricalState."$ProcName"
        }

        $PrevStatus = $Hist.status
        $PrevRestarts = [int]$Hist.restart_count

        $StatusChanged = $PrevStatus -eq "online" -and $Status -ne "online"
        $Restarted = $RestartCount -gt $PrevRestarts

        if ($StatusChanged -or $Restarted) {
            $Alert = [PSCustomObject]@{
                ProcessName = $ProcName
                Status = $Status
                PrevStatus = $PrevStatus
                Restarts = $RestartCount
                PrevRestarts = $PrevRestarts
                Cpu = "$Cpu%"
                Memory = "$MemMb MB"
                Type = if ($Restarted) { "CRASH_LOOP" } else { "OFFLINE" }
            }
            $Alerts += $Alert
        }
    }
}

# Save updated state to local JSON file
$CurrentState | ConvertTo-Json -Depth 5 | Out-File -FilePath $StateFile -Force

# Process active alerts
if ($Alerts.Count -gt 0) {
    Write-Host "[ALERT] Anomalies detected in background daemons! Preparing Discord dispatch..." -ForegroundColor Red

    if ($WebhookUrl) {
        $Fields = @()
        foreach ($A in $Alerts) {
            $Desc = "Status: $($A.Status) (was: $($A.PrevStatus))`nRestarts: $($A.Restarts) (was: $($A.PrevRestarts))`nCPU: $($A.Cpu) | Mem: $($A.Memory)"
            $Fields += @{
                name = "[!] Daemon: $($A.ProcessName)"
                value = $Desc
                inline = $false
            }
        }

        # Structure Discord Embed payload
        $PayloadObj = @{
            embeds = @(
                @{
                    title = "[!] SWAYZONE SENTINEL: DAEMON ANOMALY DETECTED"
                    color = 16711680 # Red
                    description = "One or more background daemons on your host have crashed or changed state."
                    fields = $Fields
                    timestamp = (Get-Date -Format "yyyy-MM-ddTHH:mm:sszzz")
                }
            )
        }

        $Payload = ConvertTo-Json $PayloadObj -Depth 5
        try {
            $null = Invoke-RestMethod -Uri $WebhookUrl -Method Post -Body $Payload -ContentType "application/json"
            Write-Host "[SUCCESS] Anomaly report successfully dispatched to Discord!" -ForegroundColor Green
        } catch {
            Write-Host "[WARNING] Discord dispatch failed: $_" -ForegroundColor Yellow
        }
    } else {
        Write-Host "[INFO] No Discord webhook configured. Bypassing dispatch." -ForegroundColor Gray
    }
} else {
    Write-Host "[NOMINAL] All PM2 processes are online. Uptime accumulating normally." -ForegroundColor Green
}
