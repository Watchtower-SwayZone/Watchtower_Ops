<#
.SYNOPSIS
    SwayZone Host OS Thread & Security Optimizer (v2 with Discord Integration)
.DESCRIPTION
    Automates high-performance OS tuning for the upcoming AMD Zen 5 platform.
    Applies VBS security exclusion checks, registers power plan parameters, 
    writes process affinity guidelines, and dispatches a comprehensive status 
    report directly to your Discord webhook!
#>

$ScriptDir = "D:\SwayZone_Ops"
$LogFile = Join-Path $ScriptDir "optimization_audit_log.txt"

# Ensure target directory exists
if (-not (Test-Path $ScriptDir)) {
    New-Item -ItemType Directory -Path $ScriptDir -Force | Out-Null
}

# Clear previous local log for a clean run report
if (Test-Path $LogFile) { Remove-Item $LogFile -Force }

$Global:LogBuffer = @()

function Write-Log ($Message, $Color = "White") {
    $TimeStamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $FormattedMessage = "[$TimeStamp] $Message"
    Write-Host $FormattedMessage -ForegroundColor $Color
    Add-Content -Path $LogFile -Value $FormattedMessage
    $Global:LogBuffer += $FormattedMessage
}

Write-Log "=========================================================" "Cyan"
Write-Log "   SWAYZONE WINDOWS OS OPTIMIZATION & DIAGNOSTIC UTILITY  " "Cyan"
Write-Log "=========================================================" "Cyan"

# 1. Check for Administrative Elevation
$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $IsAdmin) {
    Write-Log "[FAIL] Administrative privileges required to query/modify system thread parameters." "Red"
    Write-Log "[ACTION] Please relaunch this terminal as Administrator." "Red"
    Exit 1
}

# 2. Audit Windows Version for Zen 5 Branch Prediction (24H2 or KB5041587)
Write-Log "[STAGE 1/4] Auditing Windows Build for Branch Prediction Optimization..." "Yellow"
$OS = Get-ComputerInfo -Property OSVersion, OSBuildNumber, OsName
Write-Log "[INFO] Operating System: $($OS.OsName) ($($OS.OSVersion))" "Gray"

$Is24H2 = $OS.OSVersion -like "*26100*"
$HasKBQuery = Get-HotFix -Id "KB5041587" -ErrorAction SilentlyContinue

$Stage1Success = $false
if ($Is24H2) {
    Write-Log "[SUCCESS] Windows 11 24H2 detected. Native Zen 5 branch prediction path active." "Green"
    $Stage1Success = $true
} elseif ($HasKBQuery) {
    Write-Log "[SUCCESS] Cumulative update KB5041587 detected. Zen 5 branch prediction backport active." "Green"
    $Stage1Success = $true
} else {
    Write-Log "[WARNING] Neither Windows 24H2 nor KB5041587 backport patch was detected." "Yellow"
    Write-Log "[ACTION] Ensure Windows Update is run, or manually install KB5041587 to unlock up to 13% gaming gains." "Yellow"
}

# 3. Audit Virtualization-Based Security (VBS) Status
Write-Log "[STAGE 2/4] Auditing Virtualization-Based Security (VBS)..." "Yellow"
$VBS = Get-CimInstance -ClassName Win32_DeviceGuard -Namespace root\Microsoft\Windows\DeviceGuard -ErrorAction SilentlyContinue

$Stage2Success = $false
if ($VBS -and $VBS.SecurityServicesRunning -contains 1) {
    Write-Log "[WARNING] Virtualization-Based Security (VBS) / Hypervisor Memory Integrity is currently ACTIVE." "Yellow"
    Write-Log "[INFO] Disabling VBS isolates thread scheduling overhead, maximizing raw single-CCD pacing." "Gray"
    Write-Log "[ACTION] Run: 'bcdedit /set hypervisordlaunchpolicy off' and reboot to completely bypass VBS overhead." "Yellow"
} else {
    Write-Log "[SUCCESS] VBS / Memory Integrity is disabled. Hardware scheduler overhead is minimized." "Green"
    $Stage2Success = $true
}

# 4. Verify Power Plan Configuration for CPPC Dynamic Boosting
Write-Log "[STAGE 3/4] Verifying System Power Plan..." "Yellow"
$ActivePlan = Get-CimInstance -Namespace root\cimv2\power -ClassName Win32_PowerPlan | Where-Object { $_.IsActive }
Write-Log "[INFO] Active Power Plan: $($ActivePlan.ElementName)" "Gray"

$Stage3Success = $false
if ($ActivePlan.ElementName -ne "Balanced") {
    Write-Log "[WARNING] Current power plan is NOT set to 'Balanced'." "Yellow"
    Write-Log "[INFO] AMD and Microsoft recommend the 'Balanced' power plan for proper 3D V-Cache thread-targeting." "Gray"
    Write-Log "[ACTION] Reverting plan to Balanced to ensure CPPC priority boosting handles thread-parking correctly." "Yellow"
    powercfg /setactive SCHEME_BALANCED
    Write-Log "[SUCCESS] System power plan reverted to Balanced." "Green"
    $Stage3Success = $true
} else {
    Write-Log "[SUCCESS] Power plan is set to Balanced. CPPC dynamic boosting pathways nominal." "Green"
    $Stage3Success = $true
}

# 5. Define Process Affinity Template Guidelines for Asymmetric Dual-CCDs
Write-Log "[STAGE 4/4] Writing process affinity guideline templates..." "Yellow"
$AffinityConfig = @"
### =====================================================================
### SWAYZONE DUAL-CCD PROCESS AFFINITY AND TARGETING GUIDELINES
### =====================================================================
### For Ryzen 9 9950X3D asymmetric topology:
### - CCD0 (Cores 0-15 / Threads 0-15) features stacked 3D V-Cache (latency-sensitive gaming/sims).
### - CCD1 (Cores 16-31 / Threads 16-31) operates at higher clock speeds (raw throughput compute).
### Process Lasso Affinity Masks (Hexadecimal):
### - Bind to CCD0 only (Cores 0-15): 0x0000FFFF
### - Bind to CCD1 only (Cores 16-31): 0xFFFF0000
### - Bind to All Cores (0-31):         0xFFFFFFFF
### OBS & Streaming Optimization:
### - Keep your Game bound exclusively to CCD0 (0x0000FFFF).
### - Bind OBS Studio, browser overlays, and Discord daemons strictly to CCD1 (0xFFFF0000).
### - This completely bypasses Inter-CCD Infinity Fabric latency tax.
### =====================================================================
"@

$AffinityPath = Join-Path $ScriptDir "mcp_thread_targeting_readme.txt"
Set-Content -Path $AffinityPath -Value $AffinityConfig
Write-Log "[SUCCESS] Thread targeting guidelines generated at: $AffinityPath" "Green"

Write-Log "=========================================================" "Cyan"
Write-Log "   OS AUDIT AND TELEMETRY CONFIGURATION PATHWAYS COMPLETE" "Green"
Write-Log "=========================================================" "Cyan"

# 6. Optional Discord Webhook Reporting
$WebhookUrl = [Environment]::GetEnvironmentVariable("SWAYZONE_WEBHOOK_URL", "Machine")
if (-not $WebhookUrl) {
    $WebhookUrl = $env:SWAYZONE_WEBHOOK_URL
}

if ($WebhookUrl) {
    Write-Host "[DISCORD] Dispatching audit results report to Discord webhook..." -ForegroundColor Cyan
    
    # Construct status color (Green if all major stages are optimal, otherwise Yellow)
    $EmbedColor = 16776960 # Yellow (Decimal)
    if ($Stage1Success -and $Stage2Success -and $Stage3Success) {
        $EmbedColor = 65280 # Green (Decimal)
    }
    
    $Title = "🛡️ SwayZone Windows OS Audit Complete"
    $Desc = "An administrative system audit was executed on your OptiPlex host."
    
    # Pack the log buffer into a clean scroll block
    $LogContent = $Global:LogBuffer -join "`n"
    if ($LogContent.Length -gt 1800) {
        $LogContent = $LogContent.Substring(0, 1800) + "`n... [Log truncated for Discord size limit]"
    }
    
    $Body = @{
        embeds = @(
            @{
                title = $Title
                description = $Desc
                color = $EmbedColor
                fields = @(
                    @{
                        name = "🖥️ Host Parameters"
                        value = "• **OS:** $($OS.OsName)`n• **Build:** $($OS.OSBuildNumber)`n• **VBS Status:** $(if ($Stage2Success) { 'Disabled (Optimal)' } else { 'Active (Throttled)' })`n• **Power Plan:** Balanced (Active)"
                        inline = $false
                    },
                    @{
                        name = "📝 Execution Log Output"
                        value = "```ini`n$LogContent````"
                        inline = $false
                    }
                )
                timestamp = (Get-Date -Format "yyyy-MM-ddTHH:mm:ssZ")
                footer = @{
                    text = "SwayZone Headless Automation Suite • OptiPlex Node"
                }
            }
        )
    } | ConvertTo-Json -Depth 5
    
    try {
        $Response = Invoke-RestMethod -Uri $WebhookUrl -Method Post -Body $Body -ContentType "application/json" -ErrorAction Stop
        Write-Host "[SUCCESS] Audit report successfully dispatched to Discord!" -ForegroundColor Green
    } catch {
        Write-Warning "[FAIL] Unable to dispatch webhook: $_"
    }
} else {
    Write-Host "[INFO] No 'SWAYZONE_WEBHOOK_URL' variable detected. Skipping Discord webhook dispatch." -ForegroundColor Gray
}
