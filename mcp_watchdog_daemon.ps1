# [ENVIRONMENT: Host OS (OptiPlex) / Windows Service via NSSM (Session 0)]
# PROJECT WATCHTOWER: MCP PROCESS WATCHDOG & SCAVENGER
# Service-safe: no Write-Host, no colors, no inline conditionals.
# Structured log output only. All try/catch blocks fully explicit.

$PollInterval = 30
$LogFile      = "D:\Watchtower_Ops\logs\watchdog_service.log"

function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $ts   = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $line = "[$ts] [$Level] $Message"
    Add-Content -Path $LogFile -Value $line -Encoding UTF8
}

Write-Log "MCP Watchdog Service started."

while ($true) {

    $Interventions = 0

    # --- SCAVENGE CYCLE ---
    $Browsers = $null
    try {
        $Browsers = Get-CimInstance -ClassName Win32_Process -Filter "Name = 'chrome.exe' OR Name = 'msedge.exe'"
    }
    catch {
        Write-Log "CimInstance query failed: $($_.Exception.Message)" "ERROR"
    }

    if ($Browsers) {
        foreach ($Proc in $Browsers) {

            $Orphaned = $false

            # CHECK 1: Parent Integrity
            try {
                $Parent = Get-Process -Id $Proc.ParentProcessId -ErrorAction Stop
                if ($Parent.ProcessName -notmatch "python|node|mcp") {
                    $Orphaned = $true
                    Write-Log "PID $($Proc.ProcessId): Parent '$($Parent.ProcessName)' unauthorized. Flagging." "WARN"
                }
            }
            catch {
                $Orphaned = $true
                Write-Log "PID $($Proc.ProcessId): Parent PID $($Proc.ParentProcessId) is dead. Confirmed orphan." "WARN"
            }

            # CHECK 2: Headless CPU Spike Gate
            if ($Orphaned -eq $false) {
                try {
                    $ProcObj = Get-Process -Id $Proc.ProcessId -ErrorAction Stop
                    $ProcObj.Refresh()
                    Start-Sleep -Milliseconds 500
                    $ProcObj.Refresh()
                    $CpuLoad   = $ProcObj.CPU
                    $WinTitle  = $ProcObj.MainWindowTitle
                    if (($CpuLoad -gt 20) -and ($WinTitle -eq "")) {
                        $Orphaned = $true
                        Write-Log "PID $($Proc.ProcessId): Headless CPU spike ($CpuLoad%). Flagging." "WARN"
                    }
                }
                catch {
                    Write-Log "PID $($Proc.ProcessId): Resource check error: $($_.Exception.Message)" "DEBUG"
                }
            }

            # ERADICATE
            if ($Orphaned -eq $true) {
                Write-Log "Eradicating orphan PID $($Proc.ProcessId)" "WARN"
                try {
                    Stop-Process -Id $Proc.ProcessId -Force -ErrorAction Stop
                    $Interventions = $Interventions + 1
                }
                catch {
                    Write-Log "Stop-Process failed for PID $($Proc.ProcessId): $($_.Exception.Message)" "ERROR"
                }

                # CLEANUP: Stale MCP temp profiles
                try {
                    $TempBase = $env:LOCALAPPDATA
                    if ($TempBase) {
                        $Pattern = Join-Path $TempBase "mcp-chrome-*"
                        $Stale   = Get-ChildItem -Path $Pattern -Directory -ErrorAction SilentlyContinue
                        foreach ($Dir in $Stale) {
                            Remove-Item -Path $Dir.FullName -Recurse -Force -ErrorAction SilentlyContinue
                            Write-Log "Removed stale profile: $($Dir.FullName)" "INFO"
                        }
                    }
                }
                catch {
                    Write-Log "Profile cleanup error: $($_.Exception.Message)" "ERROR"
                }
            }

        }
    }

    Write-Log "Cycle complete. Interventions: $Interventions" "INFO"

    # --- INFLUXDB TELEMETRY ---
    $InfluxToken = $env:INFLUX_TOKEN
    if ($InfluxToken) {
        $InfluxUrl = $env:INFLUX_URL
        if (-not $InfluxUrl) {
            $InfluxUrl = "http://localhost:8086"
        }
        $InfluxOrg    = $env:INFLUX_ORG
        $InfluxBucket = $env:INFLUX_BUCKET
        $Timestamp    = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() * 1000000
        $Body         = "mcp_watchdog,node=optiplex_c2 interventions=$Interventions,status=1 $Timestamp"
        $Uri          = "$InfluxUrl/api/v2/write?org=$InfluxOrg&bucket=$InfluxBucket&precision=ns"
        $Headers      = @{ "Authorization" = "Token $InfluxToken" }

        try {
            Invoke-RestMethod -Method Post -Uri $Uri -Headers $Headers -Body $Body -ErrorAction Stop
        }
        catch {
            Write-Log "InfluxDB write failed: $($_.Exception.Message)" "WARN"
        }
    }

    Start-Sleep -Seconds $PollInterval
}
