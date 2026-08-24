<#
.SYNOPSIS
    SwayZone Unified Headless Task Scheduler Registry Wrapper
.DESCRIPTION
    Registers a single elevated, non-interactive Windows Scheduled Task that sequentializes
    log rotation and performance profiling on system startup under NT AUTHORITY\SYSTEM.
#>
$ScriptDir = "D:\SwayZone_Ops"
$ProfilerName = "swayzone-performance-profiler.py"
$RotationName = "rotate-swayzone-logs.ps1"

$ProfilerPath = Join-Path $ScriptDir $ProfilerName
$RotationPath = Join-Path $ScriptDir $RotationName
$LogPath = Join-Path $ScriptDir "telemetry_boot_log.txt"

# 1. Enforce Administrator elevation check
$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $IsAdmin) {
    Write-Error "[ERROR] This script requires elevated administrative privileges to register boot tasks."
    Write-Host "[ACTION] Please relaunch PowerShell as an Administrator and try again." -ForegroundColor Red
    Exit 1
}

# 2. Check if the physical scripts exist
if (-not (Test-Path $ProfilerPath)) {
    Write-Warning "[WARNING] Profiler payload not found at: $ProfilerPath"
}
if (-not (Test-Path $RotationPath)) {
    Write-Warning "[WARNING] Rotation payload not found at: $RotationPath"
}

# 3. Define Multi-Action Sequence
# Action 1: Rotate/Clean up the logs first (runs and exits instantly)
$Action1 = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$RotationPath`""

# Action 2: Spin up the persistent, headless telemetry profiler
$Action2 = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"& `"$ProfilerPath`" | Out-File -FilePath `"$LogPath`" -Append`""

# 4. Define Startup Trigger with 30-second delay
$Trigger = New-ScheduledTaskTrigger -AtStartup
# Workaround for AtStartup delay parameter limitation
$Trigger.Delay = "PT30S"

# 5. Define Task Settings
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Days 3)

# 6. Register Task
$TaskName = "SwayZone_Performance_Profiler"
Write-Host "[SYSTEM] Registering unified scheduled task '$TaskName'..." -ForegroundColor Cyan

try {
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false | Out-Null
        Write-Host "[SYSTEM] Legacy task detected and successfully purged." -ForegroundColor Yellow
    }

    # Register task with SYSTEM privileges
    Register-ScheduledTask -TaskName $TaskName -Action $Action1, $Action2 -Trigger $Trigger -Settings $Settings -User "NT AUTHORITY\SYSTEM" -RunLevel Highest | Out-Null
    Write-Host "[SUCCESS] Unified task '$TaskName' successfully registered with sequential Action pipeline!" -ForegroundColor Green
    Write-Host "[INFO] Flow: On Boot -> 30s Delay -> Run Log Rotation -> Launch Profiler Headlessly" -ForegroundColor Gray
} catch {
    Write-Error "[FAIL] Unified registration aborted due to system API exception: $_"
    Exit 1
}
