<#
.SYNOPSIS
Registers the SwayZone PM2 Sentinel Watchdog as a completely stealth, invisible background task (v6).
.DESCRIPTION
Writes a 3-line silent VBScript bridge to D:\SwayZone_Ops\swayzone-headless-bridge.vbs and registers a Scheduled Task 
that calls wscript.exe instead of powershell.exe directly. This completely eliminates the brief console command 
prompt flash that occurs on every 5-minute tick under legacy Windows Console Host mechanics.
#>
$ErrorActionPreference = "Stop"
$OpsDir = "D:\SwayZone_Ops"
$VbsPath = Join-Path $OpsDir "swayzone-headless-bridge.vbs"
$ScriptPath = Join-Path $OpsDir "monitor-swayzone-pm2-v6.ps1"
$LogPath = Join-Path $OpsDir "telemetry_pm2_sentinel_run_log.txt"
$TaskName = "SwayZone_PM2_Sentinel"

Write-Host "[SYSTEM] Initializing stealth registration sequence for '$TaskName' v6..."

# Ensure Operations Directory exists
if (-not (Test-Path $OpsDir)) {
    New-Item -ItemType Directory -Path $OpsDir -Force | Out-Null
}

# 1. Write the Stealth VBScript Bridge to disk
# The '0' parameter in objShell.Run tells Windows to run the process with absolutely ZERO window creation.
$VbsContent = @"
Set objShell = CreateObject("WScript.Shell")
objShell.Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -Command ""& '$ScriptPath' *>> '$LogPath'""", 0, False
"@

try {
    Set-Content -Path $VbsPath -Value $VbsContent -Force -Encoding UTF8
    Write-Host "[SYSTEM] Stealth VBScript bridge successfully written to '$VbsPath'"
} catch {
    Write-Error "[FAIL] Failed to write VBScript bridge to disk. Exception: $_"
    exit 1
}

# 2. Define the Action pointing to WSCRIPT.EXE executing our bridge
$WscriptCmd = "wscript.exe"
$ArgList = "`"$VbsPath`""
$Action = New-ScheduledTaskAction -Execute $WscriptCmd -Argument $ArgList

# 3. Define a recurring trigger (Fires on logon, repeats every 5 minutes indefinitely)
$Trigger = New-ScheduledTaskTrigger -AtLogOn

# Graft the Repetition object from a Once trigger to avoid the NullReference property-not-found error
$DummyTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 5)
$Trigger.Repetition = $DummyTrigger.Repetition

# Specify the interval and explicitly nullify the duration to loop forever without XML schema duration errors
$Trigger.Repetition.Interval = "PT5M"
$Trigger.Repetition.Duration = $null

# 4. Define the security principal (Limited privilege to completely bypass UAC prompting)
$Principal = New-ScheduledTaskPrincipal -GroupId "BUILTIN\Users" -RunLevel Limited

# 5. Set Task Settings
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)

# 6. Purge legacy instance if it exists
try {
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Write-Host "[SYSTEM] Legacy sentinel task detected. Purging current registration..."
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    }
} catch {
    Write-Warning "[WARNING] Failed to query or purge legacy tasks."
}

# 7. Register the task natively
try {
    $RegisteredTask = Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings
    Write-Host "[SUCCESS] Stealth recurring task '$TaskName' successfully registered under 'BUILTIN\Users'!"
    Write-Host "[INFO] Flow: Trigger on logon -> Repeat every 5 minutes -> Run completely hidden via VBS bridge -> Capture execution telemetry."
} catch {
    Write-Error "[FAIL] Failed to register scheduled task. Exception: $_"
    exit 1
}
