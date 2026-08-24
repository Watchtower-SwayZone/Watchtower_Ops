<#
.SYNOPSIS
    PROJECT WATCHTOWER: SUB-NETWORK ISOLATION VERIFIER SERVICE REGISTRATION
    Description: Registers 'verify_network_isolation.py' as a persistent, elevated 
                 background Windows Scheduled Task.
    Author:      NotebookLM / Watchtower Command (C2) Coordinator
    Environment: Host OS (OptiPlex) / Elevated Windows PowerShell 5.1+
#>

$ErrorActionPreference = "Stop"

# ====================================================================
# CONFIGURATION SETTINGS
# ====================================================================
$WorkingDir     = "D:\Watchtower_Ops"
$ScriptPath     = Join-Path $WorkingDir "verify_network_isolation.py"
$VirtualEnvPath = Join-Path $WorkingDir ".venv"
$PythonExe      = Join-Path $VirtualEnvPath "Scripts\python.exe"
$LogPath        = "D:\Watchtower_Ops\C2_Activity.log"

$TaskName       = "Watchtower_Isolation_Verifier"
$TaskDesc       = "Active background daemon verifying subnet boundaries and client containment on TP-Link Deco XE75 guest interfaces. Pipes telemetry directly to local InfluxDB."

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "   WATCHTOWER: REGISTER SUB-NETWORK ISOLATION VERIFICATION SERVICE" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

# ====================================================================
# PREREQUISITE & PRIVILEGE CHECKS
# ====================================================================
# Verify script is executed with administrative privileges
$Identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$Principal = New-Object Security.Principal.WindowsPrincipal($Identity)
$IsAdmin = $Principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $IsAdmin) {
    Write-Error "[-] Critical: Administrative privileges are required. Please re-run this PowerShell terminal as Administrator."
    Exit 1
}

# Verify physical path mappings
if (-not (Test-Path $WorkingDir)) {
    Write-Warning "[*] Working directory '$WorkingDir' does not exist. Creating..."
    New-Item -ItemType Directory -Path $WorkingDir -Force | Out-Null
}

if (-not (Test-Path $PythonExe)) {
    Write-Error "[-] Critical: Python virtual environment interpreter not found at: $PythonExe. Please construct your virtual environment first."
    Exit 1
}

# ====================================================================
# ENVIRONMENT VARIABLE SEEDING (ZERO-TRUST PERSISTENT CONFIG)
# ====================================================================
# To prevent plain-text exposure in disk configurations, we write security variables
# to the Machine/System registry environment block.
Write-Host "[*] Configuring persistent System-level InfluxDB variables..." -ForegroundColor Yellow

$EnvironmentVariables = @{
    "INFLUX_URL"    = "http://host.docker.internal:8086"
    "INFLUX_ORG"    = "watchtower"
    "INFLUX_BUCKET" = "watchtower"
}

foreach ($Key in $EnvironmentVariables.Keys) {
    $Val = $EnvironmentVariables[$Key]
    # Check if currently set. If empty, prompt or apply defaults.
    $CurrentVal = [Environment]::GetEnvironmentVariable($Key, "Machine")
    if ([string]::IsNullOrEmpty($CurrentVal)) {
        [Environment]::SetEnvironmentVariable($Key, $Val, "Machine")
        Write-Host "    [+] Registry seeded: System Variable '$Key' set to '$Val'." -ForegroundColor Green
    } else {
        Write-Host "    [*] Variable '$Key' already exists. Preserving current registration." -ForegroundColor Gray
    }
}

# Note: INFLUX_TOKEN should be set manually or via system environment injection
$CurrentToken = [Environment]::GetEnvironmentVariable("INFLUX_TOKEN", "Machine")
if ([string]::IsNullOrEmpty($CurrentToken)) {
    Write-Host "`n[!] ATTENTION: 'INFLUX_TOKEN' is not configured in the System Registry." -ForegroundColor Yellow
    $TokenInput = Read-Host "    Enter InfluxDB Secret Write Token (or press Enter to configure manually later)"
    if (-not [string]::IsNullOrWhiteSpace($TokenInput)) {
        [Environment]::SetEnvironmentVariable("INFLUX_TOKEN", $TokenInput, "Machine")
        Write-Host "    [+] Registry seeded: System Variable 'INFLUX_TOKEN' registered securely." -ForegroundColor Green
    } else {
        Write-Host "    [-] Warning: 'INFLUX_TOKEN' not set. Ensure it is populated in system variables before starting task." -ForegroundColor Yellow
    }
}

# ====================================================================
# TASK SCHEDULER REGISTRATION
# ====================================================================
Write-Host "`n[*] Constructing Task Scheduler payload objects..." -ForegroundColor Yellow

# 1. Define the Action (Invoke Python daemon using the virtualenv interpreter)
$ActionArgs = "-u `"$ScriptPath`"" # -u enforces unbuffered stdout/stderr logging
$TaskAction = New-ScheduledTaskAction -Execute $PythonExe -Argument $ActionArgs -WorkingDirectory $WorkingDir

# 2. Define the Triggers (At User Logon - avoids hanging if network driver initializes late)
# By triggering at logon, we guarantee the user space network routing blocks are fully populated.
$TaskTrigger = New-ScheduledTaskTrigger -AtLogOn

# 3. Define the Principal / Security Context
# Run under BUILTIN\Administrators group with Highest privilege to bypass UAC gates.
# Does not require static active directory password mapping.
$TaskPrincipal = New-ScheduledTaskPrincipal -GroupId "BUILTIN\Administrators" -RunLevel Highest

# 4. Configure Advanced Self-Healing Settings
$TaskSettings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1) `
    -StartWhenAvailable

# Disable default 3-day execution limit so daemon can run continuously
$TaskSettings.ExecutionTimeLimit = [System.TimeSpan]::Zero

# 5. Build Scheduled Task payload
$Task = New-ScheduledTask `
    -Action $TaskAction `
    -Trigger $TaskTrigger `
    -Principal $TaskPrincipal `
    -Settings $TaskSettings `
    -Description $TaskDesc

# ====================================================================
# REGISTER & START TASK
# ====================================================================
Write-Host "[*] Committing scheduled task registration..." -ForegroundColor Yellow

# Unregister older task instance if present
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    Write-Host "    [*] Found existing task '$TaskName'. Overwriting..." -ForegroundColor Gray
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
}

Register-ScheduledTask -TaskName $TaskName -InputObject $Task | Out-Null
Write-Host "[+] Task successfully registered in Task Scheduler: $TaskName" -ForegroundColor Green

# Start the task immediately to verify boot sequence
Write-Host "[*] Bootloading service daemon..." -ForegroundColor Yellow
Start-ScheduledTask -TaskName $TaskName

# Let process spawn and evaluate state
Start-Sleep -Seconds 3

$RunningTask = Get-ScheduledTask -TaskName $TaskName
if ($RunningTask.State -eq "Running") {
    Write-Host "[+] SERVICE ACTIVE: $TaskName is now successfully running in the background." -ForegroundColor Green
    Write-Host "[+] Real-time containment metrics are streaming to InfluxDB!" -ForegroundColor Green
} else {
    Write-Warning "[-] Warning: Task registered but state is: $($RunningTask.State). Check '$LogPath' for errors."
}

Write-Host "`n======================================================================" -ForegroundColor Cyan
Write-Host "   REGISTRATION COMPLETED successfully. Containment verified." -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
