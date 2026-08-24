<#
.SYNOPSIS
    SwayZone Headless Task Scheduler Registry Wrapper
    Registers the local performance profiler as a silent, high-privilege boot daemon.
.DESCRIPTION
    Creates a non-interactive, elevated Windows Scheduled Task that executes
    the swayzone-performance-profiler.py script on system startup.
    Uses NT AUTHORITY\SYSTEM to bypass TTY requirements and run completely headless.
#>

$ScriptName = "swayzone-performance-profiler.py"
$ScriptDir = "D:\SwayZone_Ops"
$ScriptPath = Join-Path $ScriptDir $ScriptName
$LogPath = Join-Path $ScriptDir "telemetry_boot_log.txt"

# 1. Enforce Administrator elevation check
$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $IsAdmin) {
    Write-Error "[ERROR] This script requires elevated administrative privileges to register boot tasks."
    Write-Host "[ACTION] Please relaunch PowerShell as an Administrator and try again." -ForegroundColor Red
    Exit 1
}

# 2. Check if the performance profiler script exists
if (-not (Test-Path $ScriptPath)) {
    Write-Warning "[WARNING] Target payload not found at: $ScriptPath"
    Write-Host "[ACTION] Creating the target directory and placeholder..." -ForegroundColor Yellow
    New-Item -ItemType Directory -Force -Path $ScriptDir | Out-Null
    # Note: Copy swayzone-performance-profiler.py to $ScriptPath before booting
}

# 3. Define the Scheduled Task Action
# We explicitly run python.exe headlessly, bypassing the execution policy and redirecting streams
$Action = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"& '$ScriptPath' | Out-File -FilePath '$LogPath' -Append`""

# 4. Define the Boot Trigger with a 30-second delay
# The delay ensures the network interface, PM2, and local WebSockets are fully bound before profiling begins
$Trigger = New-ScheduledTaskTrigger `
    -AtStartup `
    -Delay (New-TimeSpan -Seconds 30)

# 5. Define Task Settings (Allow start on battery, stop if running too long, etc.)
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Days 3)

# 6. Register the Task with high privileges (SYSTEM context)
# System context runs the powershell block invisibly, completely avoiding console popups
$TaskName = "SwayZone_Performance_Profiler"
Write-Host "[SYSTEM] Registering scheduled task '$TaskName'..." -ForegroundColor Cyan

try {
    # Delete existing task if it exists to overwrite config clean
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false | Out-Null
        Write-Host "[SYSTEM] Legacy task detected and successfully purged." -ForegroundColor Yellow
    }

    Register-ScheduledTask `
        -TaskName $TaskName `
        -Action $Action `
        -Trigger $Trigger `
        -Settings $Settings `
        -User "NT AUTHORITY\SYSTEM" `
        -RunLevel Highest `
        -Force | Out-Null

    Write-Host "[SUCCESS] Task '$TaskName' registered successfully." -ForegroundColor Green
    Write-Host "[INFO] The profiler will now execute silently 30 seconds after system boot." -ForegroundColor Green
    Write-Host "[INFO] Standard output will be captured live at: $LogPath" -ForegroundColor Gray
}
catch {
    Write-Error "[FAIL] Registration aborted due to system API exception: $_"
    Exit 1
}
