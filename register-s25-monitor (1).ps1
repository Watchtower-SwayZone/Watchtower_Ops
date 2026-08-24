<#
.SYNOPSIS
    Registers the S25 Edge Telemetry Daemon (s25_edge_monitor.py) as a persistent background service on Windows using Task Scheduler.
.DESCRIPTION
    This script automates the creation of a Windows Scheduled Task designed to run the S25 Edge ADB-to-InfluxDB telemetry stream as a background service at user logon. 
    It ensures that the process runs under the elevated context of the BUILTIN\Administrators group, utilizes the isolated python interpreter of your virtual environment, and handles environment variables securely.
.NOTES
    Environment: Host OS (OptiPlex)
    Execution Policy Required: Bypass/Unrestricted (Process scoped)
    Author: Project Watchtower Cognitive Exocortex
#>

# ====================================================================
# CONFIGURATION CONSTANTS
# ====================================================================
$ProjectRoot      = "D:\Watchtower_Ops"
$VenvPython       = "$ProjectRoot\.venv\Scripts\python.exe"
$MonitorScript    = "$ProjectRoot\s25_edge_monitor.py"
$TaskName         = "Watchtower_S25_Monitor"
$TaskDescription  = "Automated background telemetry collector for S25 Edge Mobile Node"

# InfluxDB fallback environment variables (if not already set in system/user environment)
$InfluxToken      = "your-rotated-dashboard-token"
$InfluxOrg        = "watchtower"
$InfluxBucket     = "watchtower"
$InfluxUrl        = "http://host.docker.internal:8086"

# ====================================================================
# PRE-EXECUTION CHECKS
# ====================================================================
Write-Host "====================================================================" -ForegroundColor Cyan
Write-Host " PROJECT WATCHTOWER: REGISTER S25 EDGE MONITOR BACKGROUND SERVICE" -ForegroundColor Cyan
Write-Host "====================================================================" -ForegroundColor Cyan

# 1. Verify administrative privileges
$Identity  = [Security.Principal.WindowsIdentity]::GetCurrent()
$Principal = New-Object Security.Principal.WindowsPrincipal($Identity)
if (-not $Principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Warning "[!] CRITICAL: This script must be run in an elevated Administrator session."
    Write-Warning "Please restart PowerShell as Administrator and execute again."
    Exit 1
}
Write-Host "[+] Privilege Level: Elevated (Administrator)" -ForegroundColor Green

# 2. Validate directory structures and dependencies
if (-not (Test-Path $ProjectRoot)) {
    Write-Error "[-] Project root not found at $ProjectRoot"
    Exit 1
}
if (-not (Test-Path $VenvPython)) {
    Write-Error "[-] Python virtual environment interpreter not found at $VenvPython"
    Exit 1
}
if (-not (Test-Path $MonitorScript)) {
    Write-Warning "[!] Telemetry script file not found at $MonitorScript"
    Write-Warning "    Ensure s25_edge_monitor.py is seated in $ProjectRoot before running this task."
}

# ====================================================================
# SEEDING PERSISTENT USER-LEVEL ENVIRONMENT VARIABLES
# ====================================================================
Write-Host "[*] Checking and establishing user-level environment variables..." -ForegroundColor Yellow

$UserEnvVariables = @{
    "INFLUX_TOKEN"  = $InfluxToken
    "INFLUX_ORG"    = $InfluxOrg
    "INFLUX_BUCKET" = $InfluxBucket
    "INFLUX_URL"    = $InfluxUrl
}

foreach ($Key in $UserEnvVariables.Keys) {
    $CurrentValue = [Environment]::GetEnvironmentVariable($Key, "User")
    if ([string]::IsNullOrEmpty($CurrentValue) -or $CurrentValue -eq "your-rotated-dashboard-token") {
        Write-Host "    -> Seeding variable: $Key" -ForegroundColor Gray
        [Environment]::SetEnvironmentVariable($Key, $UserEnvVariables[$Key], "User")
    } else {
        Write-Host "    -> $Key is already configured natively." -ForegroundColor Gray
    }
}

# ====================================================================
# TASK CLEANUP
# ====================================================================
$ExistingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($ExistingTask) {
    Write-Host "[*] Stale task '$TaskName' detected. Purging active registrations..." -ForegroundColor Yellow
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
}

# ====================================================================
# BUILD TASK DESIGN SPECIFICATION
# ====================================================================
Write-Host "[*] Assembling task configuration matrices..." -ForegroundColor Cyan

# Define the action payload: Executing python.exe targeting the monitor script
$Arguments  = "`"$MonitorScript`""
$TaskAction = New-ScheduledTaskAction -Execute $VenvPython -Argument $Arguments -WorkingDirectory $ProjectRoot

# Define trigger conditions: Execute immediately upon logon of any user in active session
$TaskTrigger = New-ScheduledTaskTrigger -AtLogon

# Define security settings: Run under the BUILTIN\Administrators group context with high privileges
# Bypasses the need to write cleartext passwords to disk
$TaskPrincipal = New-ScheduledTaskPrincipal -GroupId "BUILTIN\Administrators" -RunLevel Highest

# Define standard operational constraints: Auto-restart on crash up to 3 times, run on battery power
$TaskSettings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)

# ====================================================================
# REGISTER TASK TO KERNEL
# ====================================================================
Write-Host "[*] Dispatching task registration to Windows Task Scheduler..." -ForegroundColor Cyan
try {
    $RegisteredTask = Register-ScheduledTask -TaskName $TaskName -Action $TaskAction -Trigger $TaskTrigger -Principal $TaskPrincipal -Settings $TaskSettings -Description $TaskDescription -ErrorAction Stop
    Write-Host "[+] SUCCESS: S25 Telemetry background service registered successfully!" -ForegroundColor Green
    Write-Host "[+] Task Path: \ ($TaskName)" -ForegroundColor Cyan
} catch {
    Write-Error "[-] Failed to register task: $_"
    Exit 1
}

# ====================================================================
# TEST RUN & VERIFICATION
# ====================================================================
Write-Host "--------------------------------------------------------------------" -ForegroundColor Gray
Write-Host "[*] Executing test bootstrap of telemetry stream..." -ForegroundColor Cyan
Start-ScheduledTask -TaskName $TaskName

# Wait 3 seconds for the interpreter to boot up and initialize ADB
Start-Sleep -Seconds 3

# Verify task execution state
$TaskStatus = Get-ScheduledTask -TaskName $TaskName
Write-Host "[+] Current task execution state: $($TaskStatus.State)" -ForegroundColor Green
Write-Host "[+] Check D:\Watchtower_Ops\C2_Activity.log to verify metric ingestion blocks." -ForegroundColor Green
Write-Host "====================================================================" -ForegroundColor Cyan
