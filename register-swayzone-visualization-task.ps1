<#
.SYNOPSIS
    SwayZone Headless Visualization Task Registry Wrapper
.DESCRIPTION
    Registers a non-interactive, elevated Windows Scheduled Task that executes
    the visualize-swayzone-telemetry.py script automatically every time you log in.
    Uses native Windows Task Scheduler to compile your cyber-telemetry trend plot silently.
#>

$ScriptName = "visualize-swayzone-telemetry.py"
$ScriptDir = "D:\SwayZone_Ops"
$ScriptPath = Join-Path $ScriptDir $ScriptName

# 1. Enforce Administrator elevation check
$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $IsAdmin) {
    Write-Error "[ERROR] This script requires elevated administrative privileges to register user logon tasks."
    Write-Host "[ACTION] Please relaunch PowerShell as an Administrator and try again." -ForegroundColor Red
    Exit 1
}

# 2. Check if the visualization script exists
if (-not (Test-Path $ScriptPath)) {
    Write-Warning "[WARNING] Target visualization payload not found at: $ScriptPath"
    Write-Host "[ACTION] Please copy visualize-swayzone-telemetry.py to $ScriptPath before logging in." -ForegroundColor Yellow
}

# 3. Define the Scheduled Task Action
# We execute the script hidden inside power shell to completely bypass console flash popups
$Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"python `"$ScriptPath`"`""

# 4. Define the Logon Trigger (fires when the user logs in)
$Trigger = New-ScheduledTaskTrigger -AtLogon

# 5. Define Task Settings
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

# 6. Register the Task
$TaskName = "SwayZone_Telemetry_Visualizer"
Write-Host "[SYSTEM] Registering logon scheduled task '$TaskName'..." -ForegroundColor Cyan

try {
    # Delete existing task if it exists to overwrite config clean
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false | Out-Null
        Write-Host "[SYSTEM] Legacy task detected and successfully purged." -ForegroundColor Yellow
    }

    # Register task under standard limited user context for GUI session execution
    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Principal (New-ScheduledTaskPrincipal -GroupId "BUILTIN\Users" -Role Limited) | Out-Null
    
    Write-Host "[SUCCESS] Task '$TaskName' successfully registered to run on Logon." -ForegroundColor Green
    Write-Host "[INFO] The visualizer will execute silently whenever you log in, compiling metrics to D:\SwayZone_Ops\telemetry_performance_trend.png" -ForegroundColor Gray
} catch {
    Write-Error "[FAIL] Registration aborted due to system API exception: $_"
    Exit 1
}
