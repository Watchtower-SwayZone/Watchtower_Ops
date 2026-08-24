# [ENVIRONMENT: OPTIPLEX 3050 | HOST OS | SWAYZONE_OPS]
# [PATH: D:\SwayZone_Ops\sz_target_probe.ps1]
# [ROLE: SOVEREIGN PORT SWEEPER & SSDP INTERROGATION DAEMON]

$TargetIP = "192.168.68.102"
$TcpPorts = @(8001, 8002, 2869, 7676)
$TimeoutMS = 1000

Write-Host "======================================================" -ForegroundColor Cyan
Write-Host " [#] SWAYZONE AUDIT: PORT PROBE ON TARGET .102" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan

# Step 1: Pre-flight ARP and Interface Verification
Write-Host "[*] Interrogating local ARP tables for IP $TargetIP..." -ForegroundColor Yellow
$ArpRecord = arp -a | Select-String $TargetIP
if ($ArpRecord) {
    Write-Host "[+] Target active: $ArpRecord" -ForegroundColor Green
} else {
    Write-Host "[!] WARNING: No active ARP mapping resolved for $TargetIP. TV may be in deep sleep." -ForegroundColor Red
}

# Step 2: Sweeping Target TCP Ports
Write-Host "`n[*] Sweeping target TCP ports with a $TimeoutMS`ms budget..." -ForegroundColor Yellow
foreach ($Port in $TcpPorts) {
    $Socket = New-Object System.Net.Sockets.TcpClient
    $Connect = $Socket.BeginConnect($TargetIP, $Port, $null, $null)
    $Wait = $Connect.AsyncWaitHandle.WaitOne($TimeoutMS, $true)
    
    if ($Wait) {
        try {
            $Socket.EndConnect($Connect)
            Write-Host "  [+] TCP Port $Port : OPEN (Exposing Service API)" -ForegroundColor Green
        } catch {
            Write-Host "  [-] TCP Port $Port : CLOSED" -ForegroundColor DarkGray
        }
    } else {
        Write-Host "  [-] TCP Port $Port : TIMEOUT (Connection Dropped)" -ForegroundColor Red
    }
    $Socket.Close()
}

# Step 3: Probing UDP 1900 (SSDP Multicast)
Write-Host "`n[*] Broadcasting SSDP M-SEARCH query to UDP Port 1900..." -ForegroundColor Yellow
$UdpClient = New-Object System.Net.Sockets.UdpClient(0)
$UdpClient.Client.ReceiveTimeout = 1500

$SsdpQuery = "M-SEARCH * HTTP/1.1`r`n" +
              "HOST: 239.255.255.250:1900`r`n" +
              "MAN: `"ssdp:discover`"`r`n" +
              "MX: 1`r`n" +
              "ST: ssdp:all`r`n`r`n"

$Bytes = [System.Text.Encoding]::ASCII.GetBytes($SsdpQuery)
$TargetEndpoint = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Parse("239.255.255.250"), 1900)

try {
    $null = $UdpClient.Send($Bytes, $Bytes.Length, $TargetEndpoint)
    $SenderEndpoint = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Any, 0)
    
    Write-Host "[*] Listening for SSDP responses (1.5s window)..." -ForegroundColor Yellow
    while ($true) {
        $ResponseBytes = $UdpClient.Receive([ref]$SenderEndpoint)
        $ResponseText = [System.Text.Encoding]::ASCII.GetString($ResponseBytes)
        if ($SenderEndpoint.Address.ToString() -eq $TargetIP) {
            Write-Host "[+] SSDP RESPONSE CAPTURED FROM $TargetIP`:" -ForegroundColor Green
            $ResponseText -split "`r`n" | Where-Object { $_ -match "SERVER|LOCATION|USN" } | Foreach-Object { Write-Host "    $_" -ForegroundColor Gray }
        }
    }
} catch [System.Net.Sockets.SocketException] {
    Write-Host "[-] SSDP listening window completed or timed out." -ForegroundColor DarkGray
} finally {
    $UdpClient.Close()
}

Write-Host "`n======================================================" -ForegroundColor Cyan
Write-Host " [+] SWAYZONE TARGET RECON ANALYSIS COMPLETE" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
