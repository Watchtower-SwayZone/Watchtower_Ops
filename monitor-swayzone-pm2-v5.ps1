<#
.SYNOPSIS
    SwayZone PM2 Process Watchdog Sentinel v5
.DESCRIPTION
    Programmatically monitors headless background processes managed by PM2, caching
    historical state to track sudden crash loops or state transitions, and dispatching
    rich system alerts directly to Discord. Resolves legacy ANSI encoding crashes,
    PowerShell double-quote escape hazards, case-insensitive environment duplicates via
    inline Python stream sanitization, and includes a full Task Scheduler Heartbeat translation layer.
#>
[CmdletBinding()]
param(
    [switch]$Report
)

$ErrorActionPreference = "Stop"

# File definitions
$OpsDir = "D:\SwayZone_Ops"
$StateFile = Join-Path $OpsDir "swayzone_pm2_sentinel_state.json"
$WebhookUrl = $env:SWAYZONE_WEBHOOK_URL

Write-Host "[SYSTEM] Initializing PM2 Sentinel Watchdog v5..."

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

# Sanitize JSON using inline Python to eliminate case-insensitive duplicate keys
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

# Query Task Scheduler Metadata for the Heartbeat
$TaskName = "SwayZone_PM2_Sentinel"
$NextRun = "N/A"
$LastResult = "N/A"
$TaskState = "Unknown"
$LastRun = "Never (Pending)"
$LastResultFriendly = "N/A"

try {
    $Task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($Task) {
        $TaskInfo = $Task | Get-ScheduledTaskInfo
        $TaskState = $Task.State
        
        # Parse Next Run
        if ($TaskInfo.NextRunTime) {
            $NextRun = $TaskInfo.NextRunTime.ToString("yyyy-MM-dd HH:mm:ss")
        } else {
            $NextRun = "Indefinite"
        }
        
        # Parse Last Run (Intercept Windows 1999 "Never" timestamp)
        if ($TaskInfo.LastRunTime -and $TaskInfo.LastRunTime -gt (Get-Date "2000-01-01")) {
            $LastRun = $TaskInfo.LastRunTime.ToString("yyyy-MM-dd HH:mm:ss")
        } else {
            $LastRun = "Never (Pending First Run)"
        }
        
        # Translate Last Result Code
        $LastResult = $TaskInfo.LastTaskResult
        if ($LastResult -eq 0) {
            $LastResultFriendly = "0 (Success / Completed)"
        } elseif ($LastResult -eq 267011 -or $LastResult -eq 0x41303) {
            $LastResultFriendly = "0x41303 (Never Run / New Task)"
        } elseif ($LastResult -eq 267009 -or $LastResult -eq 0x41301) {
            $LastResultFriendly = "0x41301 (Task Ready / Pending)"
        } elseif ($LastResult -eq 267010 -or $LastResult -eq 0x41302) {
            $LastResultFriendly = "0x41302 (Task Running)"
        } elseif ($LastResult -eq 267012 -or $LastResult -eq 0x41304) {
            $LastResultFriendly = "0x41304 (Task Disabled)"
        } else {
            try {
                $HexVal = "0x" + [System.Convert]::ToString([int]$LastResult, 16).ToUpper()
                $LastResultFriendly = "$LastResult ($HexVal)"
            } catch {
                $LastResultFriendly = "$LastResult"
            }
        }
    }
} catch {
    Write-Host "[WARNING] Failed to query Scheduled Task metadata." -ForegroundColor Yellow
}

# Core evaluation loop
$Alerts = @()
$CurrentState = @{}
$NominalTableText = ""

foreach ($Proc in $Processes) {
    $ProcName = $Proc.name
    $Status = $Proc.pm2_env.status
    $RestartCount = [int]$Proc.pm2_env.restart_time
    $Cpu = $Proc.monit.cpu
    $MemBytes = $Proc.monit.memory
    $MemMb = [Math]::Round($MemBytes / 1MB, 1)

    # Append to nominal display list
    $NominalTableText += [string]::Format("`n{0,-22} {1,-8} {2,-10} {3,-5}% {4,-7} MB", $ProcName, $Status, $RestartCount, $Cpu, $MemMb)

    # Cache state
    $CurrentState[$ProcName] = @{
        Status = $Status
        RestartCount = $RestartCount
    }

    # Evaluate against historical state
    $PrevStatus = $null
    $PrevRestarts = 0
    if ($HistoricalState.PSObject.Properties[$ProcName]) {
        $PrevStatus = $HistoricalState."$ProcName".Status
        $PrevRestarts = [int]$HistoricalState."$ProcName".RestartCount
    }

    $IsAlert = $false
    $Reason = ""
    if ($Status -ne "online" -and $Status -ne $PrevStatus) {
        $IsAlert = $true
        $Reason = "Status degraded to '$Status'"
    } elseif ($RestartCount -gt $PrevRestarts) {
        $IsAlert = $true
        $Reason = "Restart count increased from $PrevRestarts to $RestartCount (Crash Loop Warning)"
    }

    if ($IsAlert) {
        $Alerts += [PSCustomObject]@{
            Name = $ProcName
            Status = $Status
            Restarts = $RestartCount
            CPU = "$Cpu%"
            RAM = "$MemMb MB"
            Reason = $Reason
        }
    }
}

# Save current state
$CurrentState | ConvertTo-Json -Depth 5 | Out-File -FilePath $StateFile -Force

# Define Discord webhook execution block
if ($WebhookUrl) {
    $Payload = $null
    
    if ($Alerts.Count -gt 0) {
        Write-Host "[ALERT] Anomalies detected in background daemons! Preparing Discord dispatch..." -ForegroundColor Red
        
        $AlertFields = @()
        foreach ($Alert in $Alerts) {
            $AlertFields += [PSCustomObject]@{
                name = "[!] CRITICAL DEGRADATION: $($Alert.Name)"
                value = "````nReason:    $($Alert.Reason)`nStatus:    $($Alert.Status)`nRestarts:  $($Alert.Restarts)`nCPU:       $($Alert.CPU)`nRAM:       $($Alert.RAM)`n```"
                inline = $false
            }
        }
        
        $AlertFields += [PSCustomObject]@{
            name = "Sentinel Heartbeat"
            value = "````nTask Name:   $TaskName`nTask State:  $TaskState`nLast Run:    $LastRun`nNext Run:    $NextRun`nLast Result: $LastResultFriendly`n```"
            inline = $false
        }

        $Payload = [PSCustomObject]@{
            embeds = @(
                [PSCustomObject]@{
                    title = "[!] SWAYZONE SENTINEL: DAEMON ANOMALY ALERT"
                    color = 16711680 # Red
                    description = "One or more PM2 system processes have degraded or restarted unexpectedly on the host."
                    fields = $AlertFields
                    timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
                }
            )
        }
    } elseif ($Report) {
        Write-Host "[INFO] Forced status report requested. Dispatched nominal baseline..." -ForegroundColor Cyan
        
        $Header = [string]::Format("`n{0,-22} {1,-8} {2,-10} {3,-6} {4,-10}", "App Name", "Status", "Restarts", "CPU", "RAM")
        $Divider = "`n" + ("-" * 60)
        $ProcessStatsBlock = "```" + $Header + $Divider + $NominalTableText + "`n```"

        $Payload = [PSCustomObject]@{
            embeds = @(
                [PSCustomObject]@{
                    title = "[+] SWAYZONE SENTINEL: DAEMON STATUS REPORT"
                    color = 65280 # Green
                    description = "PM2 process monitoring sentinel reports all local background subsystems are nominal."
                    fields = @(
                        [PSCustomObject]@{
                            name = "Active Background Processes"
                            value = $ProcessStatsBlock
                            inline = $false
                        },
                        [PSCustomObject]@{
                            name = "Sentinel Heartbeat"
                            value = "````nTask Name:   $TaskName`nTask State:  $TaskState`nLast Run:    $LastRun`nNext Run:    $NextRun`nLast Result: $LastResultFriendly`n```"
                            inline = $false
                        }
                    )
                    timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
                }
            )
        }
    }

    if ($Payload) {
        Write-Host "[DISCORD] Dispatching diagnostic report to Discord webhook..."
        $JsonPayload = $Payload | ConvertTo-Json -Depth 5
        try {
            Invoke-RestMethod -Uri $WebhookUrl -Method Post -Body $JsonPayload -ContentType "application/json"
            Write-Host "[SUCCESS] Diagnostics report successfully dispatched to Discord!" -ForegroundColor Green
        } catch {
            Write-Warning "[WARNING] Failed to dispatch Discord webhook. Exception: $_"
        }
    }
} else {
    Write-Host "[WARNING] SWAYZONE_WEBHOOK_URL environment variable not detected. Skipping Discord webhook dispatch." -ForegroundColor Gray
}

if ($Alerts.Count -eq 0) {
    Write-Host "[NOMINAL] All PM2 processes are online. Uptime accumulating normally." -ForegroundColor Green
}
