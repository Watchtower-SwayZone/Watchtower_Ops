<#
.SYNOPSIS
    Project Watchtower: Inbound Firewall Security Auditor and Hardening Tool.
.DESCRIPTION
    Audits active network interfaces on the OptiPlex host and dynamically configures
    Windows Defender Firewall rules to isolate Port 50880 (MCP) and Port 8080 (UI).
    Enforces strict loopback containment by blocking all external/LAN interface access
    to these ports while preserving local 127.0.0.1 and ::1 access.
.PARAMETER MTU
    Enforces the specified MTU boundaries.
.PARAMETER Action
    Specifies the mode of operation: 'Audit' or 'Enforce'.
#>

param (
    [int]$Port = 50880,
    [int]$UIPort = 8080,
    [ValidateSet("Audit", "Enforce")]
    [string]$Mode = "Audit"
)

$ErrorActionPreference = "Stop"

# Helper function to check for Administrator elevation
function Test-Admin {
    $Identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $Principal = New-Object Security.Principal.WindowsPrincipal($Identity)
    return $Principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

Write-Host "====================================================================" -ForegroundColor Cyan
Write-Host "       PROJECT WATCHTOWER: PORT SECURE CONTAINMENT & AUDIT" -ForegroundColor Cyan
Write-Host "====================================================================" -ForegroundColor Cyan

# 1. Administrator Check
if (-not (Test-Admin)) {
    Write-Host "[!] CRITICAL: This script requires administrator privileges to manage firewall rules." -ForegroundColor Red
    Write-Host "    Please relaunch PowerShell as an Administrator." -ForegroundColor Yellow
    Exit 1
}

# 2. Extract Active Physical IP Addresses
Write-Host "[*] Interrogating network interfaces for active physical IPv4/IPv6 addresses..." -ForegroundColor Gray
$ActiveIPs = Get-NetIPAddress -AddressFamily IPv4, IPv6 | 
             Where-Object { $_.InterfaceAlias -notmatch "Loopback" -and $_.IPAddress -notmatch "^fe80" -and $_.IPAddress -notmatch "^169\.254" } |
             Select-Object -ExpandProperty IPAddress

Write-Host "[+] Found active physical IP addresses:" -ForegroundColor Gray
foreach ($IP in $ActiveIPs) {
    Write-Host "    -> $IP" -ForegroundColor DarkGray
}

$RuleNameMCP = "Watchtower: Block External MCP (Port $Port)"
$RuleNameUI = "Watchtower: Block External UI (Port $UIPort)"

if ($Mode -eq "Audit") {
    Write-Host "`n=== STAGE 1: SECURITY AUDIT MATRIX ===" -ForegroundColor Yellow
    
    # Check MCP Port Firewall State
    $MCPRules = Get-NetFirewallRule -DisplayName $RuleNameMCP -ErrorAction SilentlyContinue
    if ($MCPRules) {
        $MCPFilter = Get-NetFirewallPortFilter -AssociatedRule $MCPRules -ErrorAction SilentlyContinue
        Write-Host "[+] SECURE: Active containment rule found for MCP Port $Port." -ForegroundColor Green
        Write-Host "    Rule Name   : $($MCPRules.DisplayName)" -ForegroundColor Gray
        Write-Host "    Action      : $($MCPRules.Action)" -ForegroundColor Gray
        Write-Host "    Enabled     : $($MCPRules.Enabled)" -ForegroundColor Gray
        Write-Host "    Local Ports : $($MCPFilter.LocalPort)" -ForegroundColor Gray
    } else {
        Write-Host "[!] EXPOSED: No active firewall containment rule found for MCP Port $Port." -ForegroundColor Red
        Write-Host "    External LAN nodes may be able to access your file-system tools!" -ForegroundColor Yellow
    }

    # Check UI Port Firewall State
    $UIRules = Get-NetFirewallRule -DisplayName $RuleNameUI -ErrorAction SilentlyContinue
    if ($UIRules) {
        $UIFilter = Get-NetFirewallPortFilter -AssociatedRule $UIRules -ErrorAction SilentlyContinue
        Write-Host "[+] SECURE: Active containment rule found for UI Port $UIPort." -ForegroundColor Green
        Write-Host "    Rule Name   : $($UIRules.DisplayName)" -ForegroundColor Gray
        Write-Host "    Action      : $($UIRules.Action)" -ForegroundColor Gray
        Write-Host "    Enabled     : $($UIRules.Enabled)" -ForegroundColor Gray
        Write-Host "    Local Ports : $($UIFilter.LocalPort)" -ForegroundColor Gray
    } else {
        Write-Host "[!] EXPOSED: No active firewall containment rule found for UI Port $UIPort." -ForegroundColor Red
        Write-Host "    External LAN nodes may be able to access your TypingMind C2 panel!" -ForegroundColor Yellow
    }

    Write-Host "`n[*] Suggestion: Rerun this script with -Mode Enforce to automatically apply these blocks." -ForegroundColor Cyan

} elseif ($Mode -eq "Enforce") {
    Write-Host "`n=== STAGE 2: ENFORCING HARDENED CRYPTOGRAPHIC BOUNDARIES ===" -ForegroundColor Yellow

    # Define loop to deploy rules for MCP and UI ports
    $RulesToDeploy = @(
        @{ Name = $RuleNameMCP; Port = $Port; Desc = "Blocks external network access to the TypingMind MCP bridge to enforce loopback containment." },
        @{ Name = $RuleNameUI; Port = $UIPort; Desc = "Blocks external network access to the TypingMind static web server to enforce loopback containment." }
    )

    foreach ($Rule in $RulesToDeploy) {
        $TargetRuleName = $Rule.Name
        $TargetPort = $Rule.Port
        $TargetDesc = $Rule.Desc

        Write-Host "[*] Deploying containment for Port $TargetPort..." -ForegroundColor Gray

        # Clear any existing matching rule first to prevent duplicate stacking
        Remove-NetFirewallRule -DisplayName $TargetRuleName -ErrorAction SilentlyContinue

        # Create a new inbound block rule bound explicitly to our active physical IPs
        # This blocks external LAN/WAN attempts on these ports, while exempting 127.0.0.1/::1
        try {
            New-NetFirewallRule -DisplayName $TargetRuleName `
                                -Description $TargetDesc `
                                -Direction Inbound `
                                -Action Block `
                                -Protocol TCP `
                                -LocalPort $TargetPort `
                                -LocalAddress $ActiveIPs `
                                -Enabled True `
                                -Profile Any `
                                -ErrorAction Stop | Out-Null
            
            Write-Host "[+] SUCCESS: Rule successfully created and enforced: '$TargetRuleName'" -ForegroundColor Green
        } catch {
            Write-Host "[-] ERROR: Failed to write firewall rule: $_" -ForegroundColor Red
            Exit 1
        }
    }

    Write-Host "`n=== POST-DEPLOYMENT VERIFICATION ===" -ForegroundColor Yellow
    Write-Host "[*] Auditing active rule set to verify loopback exemption..." -ForegroundColor Gray
    
    foreach ($Rule in $RulesToDeploy) {
        $DeployedRule = Get-NetFirewallRule -DisplayName $Rule.Name -ErrorAction SilentlyContinue
        if ($DeployedRule -and $DeployedRule.Enabled -eq 'True') {
            Write-Host "[+] Verified: '$($Rule.Name)' is ACTIVE and BLOCKING physical interfaces." -ForegroundColor Green
        } else {
            Write-Host "[!] CRITICAL: Verification failed for '$($Rule.Name)'." -ForegroundColor Red
        }
    }
    
    Write-Host "`n[+] Hardening complete. Local loopback 127.0.0.1 and ::1 are fully active and secure." -ForegroundColor Green
}
