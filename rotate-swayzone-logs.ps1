<#
.SYNOPSIS
SwayZone Log Rotation Utility
Rotates the telemetry log file to prevent unconstrained disk growth on the host.
.DESCRIPTION
Checks the size of the target log file. If it exceeds the threshold (default: 10MB),
it rolls the logs, maintaining up to 5 historic backup archives.
#>

$LogDir = "D:\SwayZone_Ops"
$LogFile = Join-Path $LogDir "telemetry_boot_log.txt"
$MaxSizeBytes = 10MB
$MaxBackups = 5

# Create log directory if it doesn't exist
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

if (-not (Test-Path $LogFile)) {
    Write-Host "[INFO] Telemetry log file does not exist yet. No rotation needed." -ForegroundColor Green
    Exit 0
}

$FileSize = (Get-Item $LogFile).Length

if ($FileSize -ge $MaxSizeBytes) {
    Write-Host "[ROTATION] Telemetry log file exceeds $($MaxSizeBytes / 1MB)MB. Initiating roll sequence..." -ForegroundColor Yellow
    
    # Rotate historic backups (e.g., log.txt.4 -> log.txt.5)
    for ($i = $MaxBackups - 1; $i -ge 1; $i--) {
        $OldBackup = Join-Path $LogDir "telemetry_boot_log.txt.$i"
        $NewBackup = Join-Path $LogDir "telemetry_boot_log.txt.$($i + 1)"
        if (Test-Path $OldBackup) {
            Move-Item -Path $OldBackup -Destination $NewBackup -Force
        }
    }
    
    # Roll current log to log.txt.1
    $FirstBackup = Join-Path $LogDir "telemetry_boot_log.txt.1"
    Move-Item -Path $LogFile -Destination $FirstBackup -Force
    
    # Initialize a clean log file
    New-Item -ItemType File -Path $LogFile -Force | Out-Null
    $TimeStamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path $LogFile -Value "=== Telemetry Log Rotated Cleanly on $TimeStamp ==="
    
    Write-Host "[SUCCESS] Log rotation complete. telemetry_boot_log.txt has been reset." -ForegroundColor Green
} else {
    Write-Host "[INFO] Telemetry log file is healthy ($([Math]::Round($FileSize / 1KB, 2)) KB / $($MaxSizeBytes / 1MB)MB). Skipping rotation." -ForegroundColor Green
}
