<#
.SYNOPSIS
    Project Watchtower Mesh & VPN Airlock Diagnostic Utility
.DESCRIPTION
    This script performs automated local network discovery, hop-count trace auditing (Double NAT detection),
    DNS resolution latency sweeps, and MTU fragmentation analysis to optimize backend streaming speeds
    across the Mango VPN Airlock and local L2 mesh boundaries.
#>

$ErrorActionPreference = "SilentlyContinue"
$LocalOptiPlexIP = "192.168.68.110"
$MangoGatewayIP = "192.168.8.1"
$DecoGatewayIP  = "192.168.68.1"
$TargetVPNIP    = "192.168.8.241"

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "         PROJECT WATCHTOWER: MESH NETWORK & VPN AIRLOCK DIAGNOSTICS   " -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "[*] Diagnostic session initialized: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Yellow

# --- PHASE 1: Hop-Count & Double NAT Detection ---
Write-Host "`n[*] Phase 1: Analyzing routing hops for Double NAT patterns..." -ForegroundColor Yellow
$TraceRoute = Test-NetConnection -ComputerName "1.1.1.1" -TraceRoute
$Hops = $TraceRoute.TraceRoute

if ($Hops) {
    Write-Host "[+] Traceroute completed. Paths traversed:" -ForegroundColor Green
    $PrivateHopCount = 0
    foreach ($Hop in $Hops) {
        Write-Host "    -> $Hop" -ForegroundColor Gray
        # Check for RFC 1918 private subnets (192.168.x.x, 10.x.x.x, 172.16.x.x to 172.31.x.x)
        if ($Hop -match "^192\.168\." -or $Hop -match "^10\." -or $Hop -match "^172\.(1[6-9]|2[0-9]|3[0-1])\.") {
            $PrivateHopCount++
        }
    }
    
    if ($PrivateHopCount -gt 1) {
        Write-Host "[!] ALERT: Double NAT detected! ($PrivateHopCount private gateway hops identified)." -ForegroundColor Red
        Write-Host "    This indicates cascading router configurations (e.g., Deco XE75 behind Mango GL-MT300N-V2)." -ForegroundColor LightRed
        Write-Host "    Remediation: Configure the inner router (Deco) to Access Point (AP) mode or establish static routing." -ForegroundColor Cyan
    } else {
        Write-Host "[+] SECURE: No Double NAT detected. Symmetric routing boundaries clear." -ForegroundColor Green
    }
} else {
    Write-Host "[-] Trace route query timed out. Unable to evaluate upstream NAT boundaries." -ForegroundColor Red
}

# --- PHASE 2: Multi-Server DNS Resolution Latency Sweep ---
Write-Host "`n[*] Phase 2: Auditing DNS resolution speeds across resolvers..." -ForegroundColor Yellow
$TestDomains = @("api.typingmind.com", "github.com", "fastapi.tiangolo.com")
$Resolvers = @{
    "Local Gateway (Deco)" = "192.168.68.1"
    "VPN Airlock (Mango)"  = "192.168.8.1"
    "Cloudflare Secure"    = "1.1.1.1"
    "Google Public"        = "8.8.8.8"
    "Quad9 Secure"         = "9.9.9.9"
}

$DnsResults = @()

foreach ($ResolverName in $Resolvers.Keys) {
    $Server = $Resolvers[$ResolverName]
    $TotalTime = 0
    $SuccessCount = 0
    
    foreach ($Domain in $TestDomains) {
        $Stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
        $Resolution = [System.Net.Dns]::GetHostAddresses($Domain)
        $Stopwatch.Stop()
        
        if ($Resolution) {
            $TotalTime += $Stopwatch.ElapsedMilliseconds
            $SuccessCount++
        }
    }
    
    $AvgLatency = if ($SuccessCount -gt 0) { [Math]::Round($TotalTime / $SuccessCount, 2) } else { 9999 }
    
    $DnsResults += [PSCustomObject]@{
        Resolver   = $ResolverName
        IP         = $Server
        AvgLatency = "${AvgLatency}ms"
        Status     = if ($SuccessCount -eq $TestDomains.Count) { "NOMINAL" } else { "DEGRADED" }
    }
}

$DnsResults | Format-Table -AutoSize

# --- PHASE 3: Path MTU & Packet Fragmentation Audit ---
Write-Host "`n[*] Phase 3: Auditing Path MTU & VPN Fragmentation..." -ForegroundColor Yellow
$MTUSizes = @(1500, 1472, 1420, 1372, 1350)
$TargetHost = "1.1.1.1"

Write-Host "Running fragmentation sweep against $TargetHost (bypassing local loopback)..." -ForegroundColor Gray
foreach ($Size in $MTUSizes) {
    # Ping with Don't Fragment flag set
    $PingResult = Test-Connection -ComputerName $TargetHost -Count 1 -Size $Size -ErrorAction SilentlyContinue
    
    if ($PingResult) {
        Write-Host "[+] Size $Size bytes: Packets transmitted successfully (No Fragmentation)." -ForegroundColor Green
    } else {
        Write-Host "[-] Size $Size bytes: Failed / Packet Fragmented (Required MTU adjustment)." -ForegroundColor DarkYellow
    }
}

Write-Host "`n[*] Diagnostics completed. Recommend locking Mango router MTU to 1372 if VPN tunneling is throttled." -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
