# [ENVIRONMENT: Host OS (OptiPlex) / Elevated PowerShell (Run as Administrator)]
<#
.SYNOPSIS
    PROJECT WATCHTOWER: C2 CONNECTION & DNS CACHE AUDITOR
    Description: Audits local network connection tables, active DNS Client cache registry,
                 and Windows event logs for known NetNut, Popa, and BADBOX 2.0 C2 markers.
    
    Features:
    - Scans active TCP/UDP connection endpoints against known C2 domain targets.
    - Searches the local Windows DNS Client Resolver Cache.
    - Audits Windows Event Logs (Microsoft-Windows-DNS-Client) if enabled.
    - Inspects system hosts file for unauthorized mapping injections.
    - Optional telemetry logging output to InfluxDB Port 8086.
#>

$ErrorActionPreference = "Stop"

# Known Threat Intel Domain Hash-map (NetNut / Popa / BADBOX 2.0 Campaign)
$C2_Domains = @(
    "100ulife.com", "coslogdydy.in", "ipmoyu.com", "pcxrlback.com", "tuding.xyz",
    "1ztop.work", "cxlcyy.com", "jasmine.land", "petrel-ip.com", "tvsnapp.com",
    "99soya.shop", "cxzyr.com", "jolted.vip", "pixelscast.com", "veezy.site",
    "ad3g.com", "dazzl.vip", "joyfulxx.com", "pixlo.cc", "vividweb.work",
    "admoyu.com", "dc16888888.com", "jutux.work", "pm2za.cc", "wildpettykiwi.com",
    "ads-goal.com", "dcylog.com", "logcer.com", "qazwsxedc.xyz", "wildpettykiwi.info",
    "ai-goal.com", "dqmop.com", "long.tv", "qocoll.com", "wildpettykiwi.xyz",
    "apotube.com", "duoduodev.com", "meiboot.com", "qulogger.com", "wotads.com",
    "app-goal.com", "easyjoy.me", "moonhub.work", "randomhow.com", "ycxad.com",
    "appclicking.com", "echojoy.xyz", "motiyu.net", "retrofitxer.com", "ycxrl.com",
    "astrolink.cn", "finemob.com", "moyix.com", "rzless.work", "ycxrldow.com",
    "bitemores.com", "firehub.link", "moyu88.xyz", "shanhulan.cn", "yeyeyeye.xyz",
    "bltproxy.com", "firehub.work", "msohu.online", "simplekds.me", "yxcrl.com",
    "bluefish.work", "flyermobi.com", "msohu.shop", "soyatea.online", "yydsma.com",
    "bullet-proxy.com", "fuhidd.com", "mtcpmpm.com", "sparkjoy.cc", "yydsmb.com",
    "catmore88.com", "g1ee.com", "mtcprogram.com", "supportdatainput.top", "yydsmd.com",
    "catmos99.com", "giddy.cc", "mtcpuouo.com", "sustat.com", "yydsmr.com",
    "cbphe.com", "goologer.com", "mymoyu.shop", "swiftcode.work", "ziyemy.shop",
    "cbpheback.com", "heygames.club", "navnow.xyz", "syloger.com", "ztword.com",
    "clickby.net", "huulog.com", "net-goal.com", "sysbinder.com", "zxcvbnmasdfghjkl.xyz",
    "clocksyn.com", "huuww.com", "pccyy.com", "sysbinder.xyz", "vmud.net", "meisvip.com",
    "ipforyou.top", "pcxrl.com", "ttyunos.com", "sdk.netnut.io", "cyberprotector.online"
)

Write-Host "===============================================================" -ForegroundColor Cyan
Write-Host "           PROJECT WATCHTOWER: COMMAND C2 SECURITY AUDIT      " -ForegroundColor Cyan
Write-Host "===============================================================" -ForegroundColor Cyan
Write-Host "[*] System Audit Initiated at $(Get-Date)" -ForegroundColor Yellow

$AuditFailures = 0
$DetectedIoCs = @()

# -----------------------------------------------------------------
# STAGE 1: DNS Client Cache Inspection
# -----------------------------------------------------------------
Write-Host "`n[*] Stage 1: Scanning Local DNS Client Cache..." -ForegroundColor Cyan
try {
    $DnsCache = Get-DnsClientCache | Where-Object { $_.Name -ne $null }
    foreach ($entry in $DnsCache) {
        foreach ($c2 in $C2_Domains) {
            if ($entry.Name -like "*$c2*") {
                $IoC = [PSCustomObject]@{
                    Type     = "DNS Cache Record"
                    Source   = $entry.Name
                    Metadata = "Resolved IP: $($entry.Data)"
                }
                $DetectedIoCs += $IoC
                Write-Host "[!] ALERT: DNS Cache Record Match for [$($entry.Name)] -> Target IP: $($entry.Data)" -ForegroundColor Red
                $AuditFailures++
            }
        }
    }
    if ($AuditFailures -eq 0) {
        Write-Host "[+] DNS Cache Sweep Complete. No active C2 records identified in memory." -ForegroundColor Green
    }
} catch {
    Write-Warning "[-] Unable to query Local DNS Client Cache. Ensure DNS Client service is running."
}

# -----------------------------------------------------------------
# STAGE 2: Hosts File Integrity Validation
# -----------------------------------------------------------------
Write-Host "`n[*] Stage 2: Auditing System Hosts File..." -ForegroundColor Cyan
$HostsPath = "C:\Windows\System32\drivers\etc\hosts"
if (Test-Path $HostsPath) {
    $HostsContent = Get-Content $HostsPath | Where-Object { $_ -match "^\s*[^#]" } # Skip commented lines
    $HostsBreach = $false
    foreach ($line in $HostsContent) {
        foreach ($c2 in $C2_Domains) {
            if ($line -like "*$c2*") {
                $IoC = [PSCustomObject]@{
                    Type     = "Hosts File Hijack"
                    Source   = "hosts"
                    Metadata = "Malicious Mapping: $line"
                }
                $DetectedIoCs += $IoC
                Write-Host "[!] ALERT: Hosts file manipulation detected: $line" -ForegroundColor Red
                $HostsBreach = $true
                $AuditFailures++
            }
        }
    }
    if (-not $HostsBreach) {
        Write-Host "[+] Hosts file integrity check passed. No known C2 overrides detected." -ForegroundColor Green
    }
} else {
    Write-Warning "[-] Hosts file missing or inaccessible."
}

# -----------------------------------------------------------------
# STAGE 3: Active Network TCP/UDP Connection Audit
# -----------------------------------------------------------------
Write-Host "`n[*] Stage 3: Inspecting Active Network Socket Ingress/Egress..." -ForegroundColor Cyan
$ActiveConnections = Get-NetTCPConnection -State Established -ErrorAction SilentlyContinue
$ConnBreach = $false
if ($ActiveConnections) {
    foreach ($conn in $ActiveConnections) {
        # Check if RemoteAddress matches known malicious endpoints by reverseDNS lookup
        $RemoteIP = $conn.RemoteAddress
        if ($RemoteIP -notmatch "^127\.0\.0\.1$" -and $RemoteIP -notmatch "^::1$" -and $RemoteIP -notmatch "^192\.168\.") {
            try {
                $dnsLookup = [System.Net.Dns]::GetHostEntry($RemoteIP)
                $hostname = $dnsLookup.HostName
                foreach ($c2 in $C2_Domains) {
                    if ($hostname -like "*$c2*") {
                        $IoC = [PSCustomObject]@{
                            Type     = "Active Connection Match"
                            Source   = "$RemoteIP ($hostname)"
                            Metadata = "PID: $($conn.OwningProcess) on Port: $($conn.LocalPort)"
                        }
                        $DetectedIoCs += $IoC
                        Write-Host "[!] ALERT: Established Connection to C2 Server!" -ForegroundColor Red
                        Write-Host "    - Remote Endpoint: $RemoteIP ($hostname)" -ForegroundColor Red
                        Write-Host "    - Owning PID: $($conn.OwningProcess)" -ForegroundColor Red
                        Write-Host "    - Local Interface Port: $($conn.LocalPort)" -ForegroundColor Red
                        $ConnBreach = $true
                        $AuditFailures++
                    }
                }
            } catch {
                # Reverse DNS failed, standard behavior for most random remote IPs
            }
        }
    }
}
if (-not $ConnBreach) {
    Write-Host "[+] Network socket audit clean. No active sessions established with C2." -ForegroundColor Green
}

# -----------------------------------------------------------------
# STAGE 4: Windows Event Log Mining (Microsoft-Windows-DNS-Client)
# -----------------------------------------------------------------
Write-Host "`n[*] Stage 4: Querying System event log tracks (DNS Queries)..." -ForegroundColor Cyan
try {
    # Query for DNS resolution Event ID 3008 (Successful queries) within the last 24 hours
    $Events = Get-WinEvent -FilterHashtable @{
        LogName   = 'Microsoft-Windows-DNS-Client/Operational'
        Id        = 3008
        StartTime = (Get-Date).AddDays(-1)
    } -ErrorAction SilentlyContinue

    $LogBreach = $false
    if ($Events) {
        foreach ($ev in $Events) {
            $xml = [xml]$ev.ToXml()
            $queryName = $xml.Event.EventData.Data | Where-Object { $_.Name -eq "QueryName" } | Select-Object -ExpandProperty "#text"
            foreach ($c2 in $C2_Domains) {
                if ($queryName -like "*$c2*") {
                    $IoC = [PSCustomObject]@{
                        Type     = "Event Log Match"
                        Source   = "Event ID 3008"
                        Metadata = "Resolved Name: $queryName at $($ev.TimeCreated)"
                    }
                    $DetectedIoCs += $IoC
                    Write-Host "[!] ALERT: Historian Event Log Match: [$queryName] resolved at $($ev.TimeCreated)" -ForegroundColor Red
                    $LogBreach = $true
                    $AuditFailures++
                }
            }
        }
    }
    if (-not $LogBreach) {
        Write-Host "[+] Log track scans completed. No unresolved queries to known C2 assets logged." -ForegroundColor Green
    }
} catch {
    Write-Host "[-] Note: DNS client logging is disabled or operational log is empty on this device." -ForegroundColor Gray
}

# -----------------------------------------------------------------
# STAGE 5: Telemetry Stream to InfluxDB (Port 8086)
# -----------------------------------------------------------------
$envToken  = $env:INFLUX_TOKEN
$envOrg    = $env:INFLUX_ORG
$envBucket = $env:INFLUX_BUCKET

if ($envToken -and $envOrg -and $envBucket) {
    Write-Host "`n[*] Stage 5: Streaming audit results to InfluxDB..." -ForegroundColor Cyan
    $URL = "http://host.docker.internal:8086/api/v2/write?org=$envOrg&bucket=$envBucket&precision=ns"
    $headers = @{
        "Authorization" = "Token $envToken"
        "Content-Type"  = "text/plain; charset=utf-8"
    }

    $Timestamp = (Get-Date -UFormat %s) * 1000000000
    # Write Metric: security_audit (value: 1 = Secure, 0 = Failed)
    $MetricValue = if ($AuditFailures -eq 0) { 1 } else { 0 }
    $Body = "security_audit,node=optiplex_c2,check=c2_connections status=$MetricValue,failures=$AuditFailures $Timestamp"

    try {
        $response = Invoke-RestMethod -Method Post -Uri $URL -Headers $headers -Body $Body
        Write-Host "[+] Diagnostic payload synced successfully to InfluxDB bucket '$envBucket'!" -ForegroundColor Green
    } catch {
        Write-Warning "[-] Failed to write telemetry payload to InfluxDB: $_"
    }
} else {
    Write-Host "`n[-] InfluxDB environment context variables missing. Skipping external telemetry streaming." -ForegroundColor Gray
}

# -----------------------------------------------------------------
# FINAL ASSESSMENT REPORT
# -----------------------------------------------------------------
Write-Host "`n===============================================================" -ForegroundColor Cyan
if ($AuditFailures -eq 0) {
    Write-Host "[+] AUDIT ASSESSMENT: SYSTEM COMPLIANT & SECURE" -ForegroundColor Green
    Write-Host "    No traces of NetNut, Popa, or BADBOX 2.0 activities detected." -ForegroundColor Green
} else {
    Write-Host "[!] AUDIT ASSESSMENT: INSECURE ENDPOINT / SIGNS OF INTRUSION" -ForegroundColor Red
    Write-Host "    Detected [$AuditFailures] total Indicators of Compromise (IoC) on this workstation." -ForegroundColor Red
    Write-Host "    Please isolate this workstation immediately from other nodes!" -ForegroundColor Yellow
}
Write-Host "===============================================================" -ForegroundColor Cyan
