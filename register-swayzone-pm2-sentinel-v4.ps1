<#
.SYNOPSIS
    Registers the SwayZone PM2 Sentinel Watchdog as a recurring background task (v4).
.DESCRIPTION
    Creates a Windows Scheduled Task named 'SwayZone_PM2_Sentinel' that executes the PM2 Sentinel Watchdog script
    (monitor-swayzone-pm2-v5.ps1) every 5 minutes indefinitely. Resolves the XML schema duration out-of-range
    error, the NullReferenceException on AtLogOn repetition triggers, and supports the v5 translation heartbeat engine.
#>
$ErrorActionPreference = "Stop"
$OpsDir = "D:\SwayZone_Ops"
$ScriptPath = Join-Path $OpsDir "monitor-swayzone-pm2-v5.ps1"
$LogPath = Join-Path $OpsDir "telemetry_pm2_sentinel_run_log.txt"
$TaskName = "SwayZone_PM2_Sentinel"

Write-Host "[SYSTEM] Initializing registration sequence for '$TaskName' v4..."

##### Verify source script exists on host
if (-not (Test-Path $ScriptPath)) {
    Write-Warning "[WARNING] Could not find the sentinel script at '$ScriptPath'."
}

##### 1. Define the Action
$PowerShellCmd = "powershell.exe"
$ArgList = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"& '$ScriptPath' *>> '$LogPath'`""
$Action = New-ScheduledTaskAction -Execute $PowerShellCmd -Argument $ArgList

##### 2. Define a recurring trigger (Fires on logon, repeats every 5 minutes indefinitely)
$Trigger = New-ScheduledTaskTrigger -AtLogOn

##### Graft the Repetition object from a Once trigger to avoid the NullReference property-not-found error
$DummyTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5)
$Trigger.Repetition = $DummyTrigger.Repetition

##### Specify the interval and explicitly nullify the duration to loop forever without XML schema duration errors
$Trigger.Repetition.Interval = "PT5M"
$Trigger.Repetition.Duration = $null

##### 3. Define the security principal
$Principal = New-ScheduledTaskPrincipal -GroupId "BUILTIN\Users" -RunLevel Limited

##### 4. Set Task Settings
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)

##### 5. Purge legacy instance if it exists
try {
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Write-Host "[SYSTEM] Legacy sentinel task detected. Purging current registration..."
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    }
} catch {
    Write-Warning "[WARNING] Failed to query or purge legacy tasks."
}

##### 6. Register the task natively
try {
    $RegisteredTask = Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings
    Write-Host "[SUCCESS] Recurring task '$TaskName' successfully registered under 'BUILTIN\Users' with indefinite repetition!"
    Write-Host "[INFO] Flow: Trigger on logon -> Repeat every 5 minutes -> Run headlessly -> Capture execution telemetry."
} catch {
    Write-Error "[FAIL] Failed to register scheduled task. Exception: $_"
    exit 1
}
