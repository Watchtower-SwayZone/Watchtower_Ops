<#
.SYNOPSIS
    Registers the SwayZone PM2 Sentinel Watchdog as a recurring background task.
.DESCRIPTION
    Creates a Windows Scheduled Task named 'SwayZone_PM2_Sentinel' that executes the 
    PM2 Sentinel Watchdog script (monitor-swayzone-pm2-v3.ps1) every 5 minutes.
    Runs silently in standard user-space (BUILTIN\Users) with no UAC prompt requirements.
#>

$ErrorActionPreference = "Stop"
$OpsDir = "D:\SwayZone_Ops"
$ScriptPath = Join-Path $OpsDir "monitor-swayzone-pm2-v3.ps1"
$LogPath = Join-Path $OpsDir "telemetry_pm2_sentinel_run_log.txt"
$TaskName = "SwayZone_PM2_Sentinel"

Write-Host "[SYSTEM] Initializing registration sequence for '$TaskName'..."

# Verify source script exists on host
if (-not (Test-Path $ScriptPath)) {
    Write-Warning "[WARNING] Could not find the sentinel script at '$ScriptPath'."
    Write-Warning "[WARNING] Registration will proceed, but ensure the script is present before task execution."
}

# 1. Define the Action (runs PowerShell silently, executing the sentinel and redirecting all streams to a persistent log file)
$PowerShellCmd = "powershell.exe"
$ArgList = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"& '$ScriptPath' *>> '$LogPath'`""
$Action = New-ScheduledTaskAction -Execute $PowerShellCmd -Argument $ArgList

# 2. Define a recurring trigger (Fires on logon, repeats every 5 minutes indefinitely)
$Trigger = New-ScheduledTaskTrigger -AtLogOn
$Trigger.Repetition = (New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration ([System.TimeSpan]::MaxValue)).Repetition

# 3. Define the security principal (Limited privilege to completely bypass UAC prompting)
$Principal = New-ScheduledTaskPrincipal -GroupId "BUILTIN\Users" -RunLevel Limited

# 4. Set Task Settings (allow execution on battery, wake if necessary, restart on failure)
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)

# 5. Purge legacy instance if it exists
try {
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Write-Host "[SYSTEM] Legacy sentinel task detected. Purging current registration..."
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    }
} catch {
    Write-Warning "[WARNING] Failed to query or purge legacy tasks. Attempting overwrite registration..."
}

# 6. Register the task natively
try {
    $RegisteredTask = Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings
    Write-Host "[SUCCESS] Recurring task '$TaskName' successfully registered under 'BUILTIN\Users'!"
    Write-Host "[INFO] Flow: Trigger on logon -> Repeat every 5 minutes -> Run headlessly -> Capture execution telemetry."
} catch {
    Write-Error "[FAIL] Failed to register scheduled task. Exception: $_"
    exit 1
}
