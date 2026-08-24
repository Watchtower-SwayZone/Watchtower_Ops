<#
.SYNOPSIS
    Project Watchtower: Automated self-healing daemon for the TypingMind MCP Gateway.
.DESCRIPTION
    Monitors Port 50880 and automatically recovers/restarts the MCP runner using 
    watchtower-mcp-boot.ps1 if a persistent socket failure is logged.
#>

param (
    [string]$Token = "GprGPmp5fUHJ0nohWU2wm",
    [int]$Port = 50880,
    [string]$WorkspaceDir = "D:\Watchtower_Ops",
    [int]$IntervalSeconds = 10,
    [int]$MaxFailuresBeforeRestart = 3
)

$ErrorActionPreference = "Stop"
Write-Host "=== WATCHTOWER MCP SELF-HEALING RECOVERY DAEMON ===" -ForegroundColor Cyan
Write-Host "[*] Target Port: $Port" -ForegroundColor Gray
Write-Host "[*] Workspace Directory: $WorkspaceDir" -ForegroundColor Gray
Write-Host "[*] Health Check Interval: $IntervalSeconds seconds" -ForegroundColor Gray
Write-Host "[*] Failure Threshold: $MaxFailuresBeforeRestart consecutive drops" -ForegroundColor Gray

$FailureCount = 0

while ($true) {
    $SocketHealthy = $false
    try {
        # Test if Port is bound and listening
        $Connection = Test-NetConnection -ComputerName "127.0.0.1" -Port $Port -WarningAction SilentlyContinue -ErrorAction SilentlyContinue
        if ($Connection.TcpTestSucceeded) {
            # Further verify endpoint responsiveness
            $Response = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/sse" -Method Get -TimeoutSec 3 -ErrorAction SilentlyContinue -WarningAction SilentlyContinue
            $SocketHealthy = $true
        }
    }
    catch {
        $SocketHealthy = $false
    }

    if ($SocketHealthy) {
        Write-Host "[+] [$(Get-Date -Format 'HH:mm:ss')] MCP Server status: NOMINAL" -ForegroundColor Green
        $FailureCount = 0
    } else {
        $FailureCount++
        Write-Host "[-] [$(Get-Date -Format 'HH:mm:ss')] WARNING: Health check failed ($FailureCount/$MaxFailuresBeforeRestart)" -ForegroundColor Yellow

        if ($FailureCount -ge $MaxFailuresBeforeRestart) {
            Write-Host "[!] CRITICAL: Failure threshold reached. Initiating active socket recovery..." -ForegroundColor Red
            
            # 1. Kill any stale node/npx processes on Port 50880
            Write-Host "[*] Neutralizing orphaned processes on Port $Port..." -ForegroundColor Cyan
            try {
                $PortProcesses = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
                foreach ($PID in $PortProcesses) {
                    if ($PID) {
                        Stop-Process -Id $PID -Force -ErrorAction SilentlyContinue
                        Write-Host "    -> Terminated PID $PID" -ForegroundColor Gray
                    }
                }
            } catch {
                Write-Host "    -> No matching process found or access denied." -ForegroundColor Gray
            }

            # 2. Trigger the bootstrapper to rebuild the SSE connector
            Write-Host "[*] Dispatching watchtower-mcp-boot.ps1..." -ForegroundColor Cyan
            $BootScript = Join-Path $WorkspaceDir "watchtower-mcp-boot.ps1"
            if (Test-Path $BootScript) {
                try {
                    Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$BootScript`" -Token `"$Token`" -Port $Port -WorkspaceDir `"$WorkspaceDir`"" -WindowStyle Hidden
                    Write-Host "[+] Self-healing payload executed successfully. Waiting for socket stabilization..." -ForegroundColor Green
                } catch {
                    Write-Host "[!] Error dispatching bootstrapper: $_" -ForegroundColor Red
                }
            } else {
                Write-Host "[!] CRITICAL: Could not locate bootstrapper at: $BootScript" -ForegroundColor Red
            }

            # Reset count and allow buffer time for startup
            $FailureCount = 0
            Start-Sleep -Seconds 15
        }
    }

    Start-Sleep -Seconds $IntervalSeconds
}
