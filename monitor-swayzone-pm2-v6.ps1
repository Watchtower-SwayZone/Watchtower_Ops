<#
.SYNOPSIS
SwayZone PM2 Process Watchdog Sentinel v6
.DESCRIPTION
Programmatically monitors headless background processes managed by PM2, caching historical state to track sudden crash loops or state transitions, and dispatching rich system alerts directly to Discord.
Resolves legay ANSI encoding crashes, PowerShell double-quote backtick escape hazards, case-insensitive environment duplicates, and integrates Host CPU/RAM telemetry alongside Task Scheduler Heartbeat translation.
#>
[CmdletBinding()]
param(
    [switch]$Report
)

$ErrorActionPreference = "Stop"

### File definitions
$OpsDir = "D:\SwayZone_Ops"
$StateFile = Join-Path $OpsDir "swayzone_pm2_sentinel_state.json"
$WebhookUrl = $env:SWAYZONE_WEBHOOK_URL

Write-Host "[SYSTEM] Initializing PM2 Sentinel Watchdog v6..."

### Fetch active process list from PM2
try {
    $RawJson = pm2 jlist | Out-String
    if ([string]::IsNullOrEmpty($RawJson)) { throw "PM2 returned an empty process list." }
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
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrEmpty($SanitizedJson)) { throw "Python JSON sanitization failed." }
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

### Gather Host CPU and RAM Telemetry
$HostCpu = 0
$HostRamPct = 0
try {
    $CpuLoad = Get-CimInstance -ClassName Win32_Processor | Measure-Object -Property LoadPercentage -Average
    $HostCpu = [Math]::Round($CpuLoad.Average, 1)
    
    $OS = Get-CimInstance -ClassName Win32_OperatingSystem
    $TotalRAM = $OS.TotalVisibleMemorySize
    $FreeRAM = $OS.FreePhysicalMemory
    $UsedRAM = $TotalRAM - $FreeRAM
    $HostRamPct = [Math]::Round(($UsedRAM / $TotalRAM) * 100, 1)
} catch {
    Write-Host "[WARNING] Failed to gather complete host system metrics." -ForegroundColor Yellow
}

### Query Task Scheduler Metadata for the Heartbeat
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
        
        # Handle NextRunTime
        if ($TaskInfo.NextRunTime) {
            $NextRun = $TaskInfo.NextRunTime.ToString("yyyy-MM-dd HH:mm:ss")
        } else {
            $NextRun = "Indefinite"
        }
        
        # Handle LastRunTime (Check for Windows 1999 null placeholder)
        if ($TaskInfo.LastRunTime) {
            if ($TaskInfo.LastRunTime.Year -le 2000) {
                $LastRun = "Never (Pending First Run)"
            } else {
                $LastRun = $TaskInfo.LastRunTime.ToString("yyyy-MM-dd HH:mm:ss")
            }
        }
        
        # Handle LastTaskResult (Check for 267011 / 0x41303 default and others)
        if ($null -ne $TaskInfo.LastTaskResult) {
            $LastResult = $TaskInfo.LastTaskResult
            if ($LastResult -eq 267011) {
                $LastResultFriendly = "0x41303 (New Task / Never Run)"
            } elseif ($LastResult -eq 0) {
                $LastResultFriendly = "0 (Success)"
            } else {
                $LastResultFriendly = "0x" + [System.Convert]::ToString($LastResult, 16).ToUpper()
            }
        }
    }
} catch {
    Write-Host "[WARNING] Failed to query Scheduled Task metadata." -ForegroundColor Yellow
}

### Core evaluation loop
$Alerts = @()
$CurrentState = @{}
$TableLines = @()

foreach ($Proc in $Processes) {
    $ProcName = $Proc.name
    $Status = $Proc.pm2_env.status
    $RestartCount = [int]$Proc.pm2_env.restart_time
    $Cpu = $Proc.monit.cpu
    $MemBytes = $Proc.monit.memory
    $MemMb = [Math]::Round($MemBytes / 1MB, 1)

    # Save current state for next delta calculation
    $CurrentState[$ProcName] = @{
        status = $Status
        restarts = $RestartCount
    }

    # Format process stats row for reporting
    $TableLines += [PSCustomObject]@{
        Name     = $ProcName
        Status   = $Status
        Restarts = $RestartCount
        CPU      = "$Cpu%"
        RAM      = "$MemMb`MB"
    }

    # Evaluate anomalies against historical cache
    if ($HistoricalState.PSObject.Properties[$ProcName]) {
        $Prev = $HistoricalState."$ProcName"
        $PrevStatus = $Prev.status
        $PrevRestarts = [int]$Prev.restarts

        # Trigger alert if status goes offline or restart counter increments
        if ($Status -ne "online" -and $PrevStatus -eq "online") {
            $Alerts += "[CRITICAL] $ProcName transitioned from ONLINE to $Status"
        } elseif ($RestartCount -gt $PrevRestarts) {
            $Delta = $RestartCount - $PrevRestarts
            $Alerts += "[CRASH] $ProcName experienced $Delta unexpected restart(s)! (Total: $RestartCount)"
        }
    } elseif ($Status -ne "online") {
        # First-run catch for processes already in a degraded state
        $Alerts += "[DEGRADED] $ProcName initialized in $Status state"
    }
}

### Save current state to cache
$CurrentState | ConvertTo-Json -Depth 5 | Out-File -FilePath $StateFile -Force

### Build process status table block safely bypassing double-quoted backtick traps
$Header = "ID/Name              | Status   | Restarts | CPU  | Memory`n"
$Divider = "---------------------|----------|----------|------|---------`n"
$NominalTableText = ""
foreach ($Line in $TableLines) {
    $PaddedName = $Line.Name.PadRight(20).Substring(0, 20)
    $PaddedStatus = $Line.Status.PadRight(8).Substring(0, 8)
    $PaddedRestarts = $Line.Restarts.ToString().PadRight(8).Substring(0, 8)
    $PaddedCpu = $Line.CPU.PadRight(4).Substring(0, 4)
    $PaddedRam = $Line.RAM.PadRight(7).Substring(0, 7)
    $NominalTableText += "$PaddedName | $PaddedStatus | $PaddedRestarts | $PaddedCpu | $PaddedRam`n"
}

# Safely construct the markdown block via single-quoted concatenation
$Backticks = '```'
$ProcessStatsBlock = $Backticks + "`n" + $Header + $Divider + $NominalTableText + $Backticks

### Dispatch Discord notifications if webhook exists
if ($WebhookUrl) {
    $Payload = $null
    
    if ($Alerts.Count -gt 0) {
        Write-Host "[ALERT] Anomalies detected in background daemons! Preparing Discord dispatch..." -ForegroundColor Red
        
        $AlertDescription = "The following anomalies were detected on the host:`n`n"
        foreach ($Alert in $Alerts) {
            $AlertDescription += "* $Alert`n"
        }
        $AlertDescription += "`n" + $ProcessStatsBlock
        
        $Payload = @{
            embeds = @(
                @{
                    title = "[!] SWAYZONE SENTINEL: DAEMON ANOMALY DETECTED"
                    color = 16711680 # Red
                    description = $AlertDescription
                    fields = @(
                        @{
                            name = "Host System Metrics"
                            value = "CPU Usage: $HostCpu%`nRAM Usage: $HostRamPct%"
                            inline = $true
                        },
                        @{
                            name = "Sentinel Heartbeat"
                            value = "State: $TaskState`nLast Run: $LastRun`nNext Run: $NextRun`nLast Result: $LastResultFriendly"
                            inline = $true
                        }
                    )
                    timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
                }
            )
        } | ConvertTo-Json -Depth 10
    } elseif ($Report) {
        Write-Host "[REPORT] Executing manual system status report dispatch..." -ForegroundColor Cyan
        
        $ReportDescription = "Manual Host Diagnostic Check nominal.`n`n" + $ProcessStatsBlock
        
        $Payload = @{
            embeds = @(
                @{
                    title = "[+] SWAYZONE SENTINEL: SYSTEM STATUS REPORT"
                    color = 65280 # Green
                    description = $ReportDescription
                    fields = @(
                        @{
                            name = "Host System Metrics"
                            value = "CPU Usage: $HostCpu%`nRAM Usage: $HostRamPct%"
                            inline = $true
                        },
                        @{
                            name = "Sentinel Heartbeat"
                            value = "State: $TaskState`nLast Run: $LastRun`nNext Run: $NextRun`nLast Result: $LastResultFriendly"
                            inline = $true
                        }
                    )
                    timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ss.fffZ")
                }
            )
        } | ConvertTo-Json -Depth 10
    }

    if ($Payload) {
        Write-Host "[DISCORD] Dispatching audit results report to Discord webhook..."
        try {
            Invoke-RestMethod -Uri $WebhookUrl -Method Post -Body $Payload -ContentType "application/json"
            Write-Host "[SUCCESS] Diagnostics report successfully dispatched to Discord!" -ForegroundColor Green
        } catch {
            Write-Error "[FAIL] Failed to dispatch Discord webhook payload. Error: $_"
        }
    }
} else {
    Write-Host "[WARNING] SWAYZONE_WEBHOOK_URL environment variable not detected. Skipping Discord webhook dispatch." -ForegroundColor Gray
}

if ($Alerts.Count -eq 0) {
    Write-Host "[NOMINAL] All PM2 processes are online. Uptime accumulating normally." -ForegroundColor Green
}
