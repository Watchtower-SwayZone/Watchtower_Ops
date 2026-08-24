# [ENVIRONMENT: OPTIPLEX 3050 | HOST OS | D:\SwayZone_Ops]
# [PATH: D:\SwayZone_Ops\sz_ping_test.ps1]
# [ROLE: OLLAMA COGNITIVE PORT PINGER & INFLUXDB METRICS DISPATCHER]

# Force terminal output stream to UTF-8 to prevent string serialization leaks
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# =====================================================================
# CONFIGURATION & PARAMETERS (Dynamic Environment Injection)
# =====================================================================
$WorkspaceRoot = "D:\SwayZone_Ops"
$EnvPath = Join-Path $WorkspaceRoot ".env"

# Standard Default Mappings (Safely overwritten by local .env profile)
$INFLUX_URL = "http://localhost:8086"
$INFLUX_TOKEN = "LANCE-1985-SECURE"
$INFLUX_ORG = "SwayZone"
$INFLUX_BUCKET = "telemetry"
$OLLAMA_URL = "http://localhost:11434"

# 1. Parse local NTFS .env file to override default parameters safely
if (Test-Path $EnvPath) {
    Get-Content $EnvPath | ForEach-Object {
        $Line = $_.Trim()
        if ($Line -match "^(?!\s*#)\s*([^=]+)\s*=\s*(.*)$") {
            $Key = $Matches[1].Trim()
            $Value = $Matches[2].Trim().Trim("'").Trim('"')
            
            # Map specific environment configurations
            switch ($Key) {
                "INFLUXDB_URL"   { $INFLUX_URL = $Value }
                "INFLUXDB_TOKEN" { $INFLUX_TOKEN = $Value }
                "INFLUXDB_ORG"   { $INFLUX_ORG = $Value }
                "INFLUXDB_BUCKET" { $INFLUX_BUCKET = $Value }
                "OLLAMA_URL"     { $OLLAMA_URL = $Value }
            }
        }
    }
}

Write-Host "======================================================" -ForegroundColor Cyan
Write-Host " [#] SWAYZONE AUDIT: LATENCY DIAGNOSTIC PROBE" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "[*] Probing local loopback Port 11434 (Inference Engine)..." -ForegroundColor Yellow

# =====================================================================
# STEP 1: DETECT ACTIVE OLLAMA MODEL VIA REGISTRY CHECK
# =====================================================================
$ActiveModel = "tinydolphin:latest" # Default fallback
try {
    # Bypasses the Internet Explorer parser lock by using Invoke-RestMethod natively
    $TagsResponse = Invoke-RestMethod -Uri "$OLLAMA_URL/api/tags" -Method Get -TimeoutSec 3 -ErrorAction Stop
    if ($TagsResponse -and $TagsResponse.models) {
        $ModelsList = $TagsResponse.models.name
        if ($ModelsList -contains "tinydolphin:latest") {
            $ActiveModel = "tinydolphin:latest"
        } elseif ($ModelsList -contains "dolphin-llama3:latest") {
            $ActiveModel = "dolphin-llama3:latest"
        } elseif ($ModelsList.Count -gt 0) {
            $ActiveModel = $ModelsList[0]
        }
    }
} catch {
    Write-Host "[-] WARNING: Could not query model registry. Falling back to default model config." -ForegroundColor Red
}

Write-Host "[+] Target model locked to: $ActiveModel" -ForegroundColor Green

# =====================================================================
# STEP 2: MEASURE INFERENCE PROBE LATENCY
# =====================================================================
# Instantiate diagnostic stopwatch for microsecond-accurate tracking
$Stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

$Success = 0
$StatusCode = 0
$LatencyMS = 0.0

$Payload = @{
    model = $ActiveModel
    prompt = "ping"
    stream = $false
    options = @{
        num_predict = 1 # Force strict truncation to protect CPU core starvation
    }
} | ConvertTo-Json -Compress

try {
    $Bytes = [System.Text.Encoding]::UTF8.GetBytes($Payload)
    # Target the local endpoint
    $Response = Invoke-RestMethod -Uri "$OLLAMA_URL/api/generate" -Method Post -Body $Bytes -ContentType "application/json" -TimeoutSec 15 -ErrorAction Stop
    
    $Stopwatch.Stop()
    $LatencyMS = [Math]::Round($Stopwatch.Elapsed.TotalMilliseconds, 2)
    $Success = 1
    $StatusCode = 200
    Write-Host "[+] Latency: $LatencyMS ms | Status: SUCCESS" -ForegroundColor Green
} catch {
    $Stopwatch.Stop()
    $LatencyMS = [Math]::Round($Stopwatch.Elapsed.TotalMilliseconds, 2)
    $Success = 0
    # Extract status code if available
    if ($_.Exception.Response) {
        $StatusCode = [int]$_.Exception.Response.StatusCode
    } else {
        $StatusCode = 500
    }
    Write-Host "[!] HTTP Exception encountered: $_" -ForegroundColor Red
    Write-Host "[-] Latency: $LatencyMS ms | Status: FAILED (Code $StatusCode)" -ForegroundColor Red
}

# =====================================================================
# STEP 3: DISPATCH TELEMETRY METRICS TO INFLUXDB
# =====================================================================
$InfluxWriteUrl = "$INFLUX_URL/api/v2/write?org=$INFLUX_ORG&bucket=$INFLUX_BUCKET&precision=ms"
$Headers = @{
    "Authorization" = "Token $INFLUX_TOKEN"
}

# Format telemetry metric using standard InfluxDB Line Protocol
$HostName = [System.Net.Dns]::GetHostName()
$LineProtocol = "ollama_inference,host=$HostName,model=$ActiveModel latency_ms=$LatencyMS,status_code=$StatusCode`i,success=$Success`i"

Write-Host "`n[*] Dispatching telemetry metrics to InfluxDB..." -ForegroundColor Yellow

try {
    $LineBytes = [System.Text.Encoding]::UTF8.GetBytes($LineProtocol)
    $null = Invoke-RestMethod -Uri $InfluxWriteUrl -Method Post -Headers $Headers -Body $LineBytes -ContentType "text/plain; charset=utf-8" -TimeoutSec 5 -ErrorAction Stop
    Write-Host "[+] Metrics successfully ingested into database." -ForegroundColor Green
} catch {
    Write-Host "[!] InfluxDB Ingestion Failed: $_" -ForegroundColor Red
    Write-Host "[-] Payload was: $LineProtocol" -ForegroundColor DarkGray
}

Write-Host "`n======================================================" -ForegroundColor Cyan
Write-Host " [+] COGNITIVE TELEMETRY CYCLE COMPLETE" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
