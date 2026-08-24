<#
.SYNOPSIS
    Project Watchtower: Windows Network MTU Configuration Utility
.DESCRIPTION
    This script programmatically configures the Maximum Transmission Unit (MTU) size
    on selected or active Windows network interfaces to prevent packet fragmentation
    over the Mango VPN Airlock and L2 mesh subnet boundaries.
.PARAMETER MTU
    The optimized MTU size to apply. Default is 1372 (recommended for Proton/FastestVPN over Mango).
.PARAMETER InterfaceAlias
    Optional target interface name. If omitted, the script lists active interfaces and prompts or targets automatically.
.EXAMPLE
    .\configure-mesh-mtu.ps1 -MTU 1372
#>

[CmdletBinding()]
param (
    [int]$MTU = 1372,
    [string]$InterfaceAlias
)

# 1. Enforce Administrator Elevation
$IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $IsAdmin) {
    Write-Host "[-] Critical Error: This script must be executed with Administrator privileges." -ForegroundColor Red
    Write-Host "[*] Relaunching in an elevated PowerShell session..." -ForegroundColor Yellow
    try {
        Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs -ErrorAction Stop
    } catch {
        Write-Error "Failed to elevate privileges. Please run PowerShell as Administrator manually."
    }
    Exit
}

Write-Host "=== PROJECT WATCHTOWER: MESH IP ADAPTER MTU TUNER ===" -ForegroundColor Cyan
Write-Host "[*] Target Optimization MTU: $MTU bytes" -ForegroundColor Yellow

# 2. Enumerate Active IPv4 Network Interfaces
Write-Host "[*] Scanning physical and virtual interfaces..." -ForegroundColor Yellow
$ActiveInterfaces = Get-NetAdapter | Where-Object { $_.Status -eq "Up" }

if ($ActiveInterfaces.Count -eq 0) {
    Write-Error "No active network adapters identified on this host."
    Exit
}

# 3. Filter or Apply MTU Configuration
foreach ($Adapter in $ActiveInterfaces) {
    $Alias = $Adapter.Name
    $CurrentIPs = (Get-NetIPAddress -InterfaceAlias $Alias -AddressFamily IPv4).IPAddress
    
    # Check if the interface is bound to the target subnets (192.168.68.x or 192.168.8.x)
    $IsTargetSubnet = $false
    foreach ($IP in $CurrentIPs) {
        if ($IP -like "192.168.68.*" -or $IP -like "192.168.8.*" -or $IP -like "10.*") {
            $IsTargetSubnet = $true
        }
    }

    # Check if custom InterfaceAlias was specified
    if ($InterfaceAlias -and $Alias -notmatch $InterfaceAlias) {
        continue
    }

    $IPString = [string]::Join(", ", $CurrentIPs)
    Write-Host "`n[*] Found Adapter: $Alias" -ForegroundColor Cyan
    Write-Host "    - Connection: $($Adapter.InterfaceDescription)"
    Write-Host "    - IP Addresses: $IPString"
    
    # Get current MTU
    $NetIPInterface = Get-NetIPInterface -InterfaceAlias $Alias -AddressFamily IPv4 -ErrorAction SilentlyContinue
    if ($NetIPInterface) {
        $CurrentMTU = $NetIPInterface.NlMtu
        Write-Host "    - Current MTU: $CurrentMTU bytes"
        
        if ($CurrentMTU -eq $MTU) {
            Write-Host "    [+] Status: Adapter is already optimized to $MTU bytes." -ForegroundColor Green
            continue
        }

        # Enforce MTU set persistently
        Write-Host "    [*] Applying persistent MTU set ($MTU) via NetIPInterface..." -ForegroundColor Yellow
        try {
            # Method A: Modern NetIPInterface Cmdlet
            Set-NetIPInterface -InterfaceAlias $Alias -AddressFamily IPv4 -NlMtu $MTU -ErrorAction Stop
            
            # Method B: netsh legacy fallback (robustness backup for old OS or virtual interfaces)
            netsh interface ipv4 set subinterface "$Alias" mtu=$MTU store=persistent | Out-Null
            
            # Verify
            $UpdatedNetIPInterface = Get-NetIPInterface -InterfaceAlias $Alias -AddressFamily IPv4
            if ($UpdatedNetIPInterface.NlMtu -eq $MTU) {
                Write-Host "    [+] SUCCESS: Successfully optimized $Alias MTU to $MTU!" -ForegroundColor Green
            } else {
                Write-Host "    [!] Warning: Value verification failed on $Alias." -ForegroundColor Orange
            }
        } catch {
            Write-Warning "Failed to set MTU on $Alias. Reason: $_"
        }
    }
}

# 4. Flush Client DNS Cache to prevent stale resolution routes
Write-Host "`n[*] Flushing local DNS resolver cache to enforce adaptation..." -ForegroundColor Yellow
Clear-DnsClientCache
Write-Host "[+] Local DNS cache flushed successfully." -ForegroundColor Green

Write-Host "`n=======================================================" -ForegroundColor Cyan
Write-Host "[+] MTU Tuning complete. Monitor TypingMind SSE streams for lag reductions." -ForegroundColor Green
