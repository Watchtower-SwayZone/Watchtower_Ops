<#
.SYNOPSIS
    SwayZone Unified Headless Visualization & Dispatch Task Registry Wrapper
.DESCRIPTION
    Registers a single non-interactive Windows Scheduled Task that sequentializes
    local telemetry trend rendering and Discord webhook dispatching on user logon
    under the BUILTIN\Users group context with Limited privileges.
#>

$ScriptDir = "D:\SwayZone_Ops"
$VisualizerName = "visualize-swayzone-telemetry.py"
$DiscordName = "send-swayzone-telemetry-to-discord.py"

$VisualizerPath = Join-Path $ScriptDir $VisualizerName
$DiscordPath = Join-Path $ScriptDir $DiscordName

# 1. Enforce Administrator elevation check
$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $IsAdmin) {
    Write-Error "[ERROR] This script requires elevated administrative privileges to register scheduled tasks."
    Write-Host "[ACTION] Please relaunch PowerShell as an Administrator and try again." -ForegroundColor Red
    Exit 1
}

# 2. Check if the physical scripts exist
if (-not (Test-Path $VisualizerPath)) {
    Write-Warning "[WARNING] Visualizer payload not found at: $VisualizerPath"
}
if (-not (Test-Path $DiscordPath)) {
    Write-Warning "[WARNING] Discord dispatcher payload not found at: $DiscordPath"
}

# 3. Define Multi-Action Sequence
# Action 1: Compile the local performance trend plot (runs headlessly)
$Action1 = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"python `"$VisualizerPath`"`""

# Action 2: Dispatch the rich embed report with the new plot to Discord
$Action2 = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -Command `"python `"$DiscordPath`"`""

# 4. Define Logon Trigger (fires when any user logs into the GUI session)
$Trigger = New-ScheduledTaskTrigger -AtLogon

# 5. Define Task Settings (Allow start on battery, run as soon as possible if missed)
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

# 6. Define Principal (Runs under Limited permissions to prevent UAC flash and allow GUI folder access)
$Principal = New-ScheduledTaskPrincipal -GroupId "BUILTIN\Users" -RunLevel Limited

# 7. Register the Task
$TaskName = "SwayZone_Telemetry_Visualizer"
Write-Host "[SYSTEM] Registering unified logon scheduled task '$TaskName'..." -ForegroundColor Cyan

try {
    # Delete existing task if it exists to overwrite config clean
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false | Out-Null
        Write-Host "[SYSTEM] Legacy visualizer task detected and successfully purged." -ForegroundColor Yellow
    }

    # Register the unified task with sequential action array
    Register-ScheduledTask -TaskName $TaskName -Action @($Action1, $Action2) -Trigger $Trigger -Settings $Settings -Principal $Principal | Out-Null
    
    Write-Host "[SUCCESS] Unified logon task '$TaskName' successfully registered under 'BUILTIN\Users'!" -ForegroundColor Green
    Write-Host "[INFO] Flow: User Logon -> Render trend plot ($VisualizerName) -> Dispatch Embed report ($DiscordName) headlessly." -ForegroundColor Gray
} catch {
    Write-Error "[FAIL] Unified logon registration aborted due to system API exception: $_"
    Exit 1
}
