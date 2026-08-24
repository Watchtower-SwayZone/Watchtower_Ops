<#
.SYNOPSIS
SwayZone Unified Headless Visualization, Optimization & Dispatch Task Registry Wrapper (v5)
.DESCRIPTION
Registers a single non-interactive Windows Scheduled Task that sequentializes:
1. Native Windows OS Parameter Auditing (optimize-swayzone-windows-v5.ps1)
2. Local Telemetry Trend Plot Rendering (visualize-swayzone-telemetry.py)
3. Discord Webhook Report Dispatching (send-swayzone-telemetry-to-discord.py)
Under the BUILTIN\Users group context with Limited privileges on user logon, now with a 10-second delay to ensure the network is fully initialized.
#>

$ScriptDir = "D:\SwayZone_Ops"
$OptimizerName = "optimize-swayzone-windows-v5.ps1"
$VisualizerName = "visualize-swayzone-telemetry.py"
$DiscordName = "send-swayzone-telemetry-to-discord.py"

$OptimizerPath = Join-Path $ScriptDir $OptimizerName
$VisualizerPath = Join-Path $ScriptDir $VisualizerName
$DiscordPath = Join-Path $ScriptDir $DiscordName
$LogonLogPath = Join-Path $ScriptDir "telemetry_logon_run_log.txt"

# 1. Enforce Administrator elevation check
$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $IsAdmin) {
    Write-Error "[ERROR] This script requires elevated administrative privileges to register scheduled tasks."
    Write-Host "[ACTION] Please relaunch PowerShell as an Administrator and try again." -ForegroundColor Red
    Exit 1
}

# 2. Check if the physical scripts exist
if (-not (Test-Path $OptimizerPath)) { Write-Warning "[WARNING] OS Optimizer payload not found at: $OptimizerPath" }
if (-not (Test-Path $VisualizerPath)) { Write-Warning "[WARNING] Visualizer payload not found at: $VisualizerPath" }
if (-not (Test-Path $DiscordPath)) { Write-Warning "[WARNING] Discord dispatcher payload not found at: $DiscordPath" }

# 3. Define Multi-Action Sequence with logging redirection to prevent silent failures
$Action1 = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"$OptimizerPath *>> '$LogonLogPath'`""
$Action2 = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"python '$VisualizerPath' *>> '$LogonLogPath'`""
$Action3 = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"python '$DiscordPath' *>> '$LogonLogPath'`""

# 4. Define Logon Trigger with a 10-second delay to allow DHCP/Network configuration to stabilize
$Trigger = New-ScheduledTaskTrigger -AtLogon
$Trigger.Delay = "PT10S"

# 5. Define Task Settings (Allow start on battery, run as soon as possible if missed)
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

# 6. Define Principal (Runs under Limited permissions to prevent UAC flash and allow GUI folder access)
$Principal = New-ScheduledTaskPrincipal -GroupId "BUILTIN\Users" -RunLevel Limited

# 7. Register the Task
$TaskName = "SwayZone_Telemetry_Visualizer"
Write-Host "[SYSTEM] Registering unified logon scheduled task '$TaskName' with 10s delay and error logging..." -ForegroundColor Cyan

try {
    # Delete existing task if it exists to overwrite config clean
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false | Out-Null
        Write-Host "[SYSTEM] Legacy visualizer task detected and successfully purged." -ForegroundColor Yellow
    }
    
    Register-ScheduledTask -TaskName $TaskName -Action $Action1, $Action2, $Action3 -Trigger $Trigger -Settings $Settings -Principal $Principal | Out-Null
    Write-Host "[SUCCESS] Unified logon task '$TaskName' successfully registered under 'BUILTIN\Users' with 10-second network buffer!" -ForegroundColor Green
} catch {
    Write-Error "[FAIL] Unified logon registration aborted due to system API exception: $_"
    Exit 1
}
