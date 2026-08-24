<#
.SYNOPSIS
    Project Watchtower - Workspace Asset Sanitization & Bloat Cleanup Tool
.DESCRIPTION
    This script inspects the local D:\Watchtower_Ops workspace to identify,
    isolate, and safely clean up oversized binary blobs, temporary browser downloads,
    and database write-ahead transaction logs (WAL) that cause Git push synchronization hangs.
.PARAMETER MaxSizeMB
    The size threshold (in Megabytes) above which files will be flagged for inspection. Default is 10MB.
.PARAMETER Force
    Forcefully delete untracked/temporary files without prompting for confirmation.
.EXAMPLE
    .\clean-heavy-assets.ps1 -MaxSizeMB 10
#>

param (
    [int]$MaxSizeMB = 10,
    [switch]$Force = $false
)

Clear-Host
$UsableThresholdBytes = $MaxSizeMB * 1024 * 1024

Write-Host "======================================================================" -ForegroundColor Blue
Write-Host "     PROJECT WATCHTOWER: WORKSPACE SANITIZATION & DE-BLOAT TOOL" -ForegroundColor Blue
Write-Host "======================================================================" -ForegroundColor Blue

# Define protected paths that we MUST NOT blindly delete (e.g., Python Virtual Environment)
$ProtectedDirs = @(".venv", "Coral_Env", ".git")
$TargetWorkspace = Get-Location

Write-Host "[*] Target Workspace: $TargetWorkspace" -ForegroundColor Cyan
Write-Host "[*] Size Threshold: $MaxSizeMB MB ($UsableThresholdBytes bytes)" -ForegroundColor Cyan
Write-Host "[*] Scanning directories... (Excluding protected environments: $($ProtectedDirs -join ', '))" -ForegroundColor Cyan
Write-Host "----------------------------------------------------------------------" -ForegroundColor Gray

# 1. Scan for large files
$AllLargeFiles = Get-ChildItem -Path $TargetWorkspace -Recurse -File -ErrorAction SilentlyContinue | Where-Object {
    $file = $_
    $isProtected = $false
    foreach ($dir in $ProtectedDirs) {
        if ($file.FullName -like "*\$dir\*") { $isProtected = $true; break }
    }
    ($file.Length -ge $UsableThresholdBytes) -and (-not $isProtected)
}

if ($AllLargeFiles.Count -eq 0) {
    Write-Host "[+] SUCCESS: No oversized blobs detected outside protected boundaries." -ForegroundColor Green
} else {
    Write-Host "[!] ALERT: Found $($AllLargeFiles.Count) oversized file(s) (> $MaxSizeMB MB):" -ForegroundColor Yellow
    $AllLargeFiles | ForEach-Object {
        $sizeMB = [math]::Round($_.Length / 1MB, 2)
        Write-Host "    -> [$sizeMB MB] $_.FullName" -ForegroundColor DarkYellow
    }
}

# 2. Check for Specific Known Culprits (PostgreSQL WAL, Temp Downloads)
Write-Host "----------------------------------------------------------------------" -ForegroundColor Gray
Write-Host "[*] Performing targeted analysis for known database/temp culprits..." -ForegroundColor Cyan

$InsecureItems = @()

# A. Scan for PostgreSQL Write-Ahead Logs (WAL)
$WalFiles = Get-ChildItem -Path "$TargetWorkspace\postgres_data\pg_wal", "$TargetWorkspace\pg_wal" -File -Recurse -ErrorAction SilentlyContinue
if ($WalFiles) {
    Write-Host "[!] pg_wal directory contains active transaction logs ($($WalFiles.Count) files)." -ForegroundColor Yellow
    # Warn about deleting WAL files while PG is running
    Write-Host "    [WARNING] Deleting pg_wal files while PostgreSQL is active can CORRUPT your database." -ForegroundColor Red
    Write-Host "    Only clean these if the database container is stopped and discarded, or if they are orphaned." -ForegroundColor Red
    $WalFiles | ForEach-Object { $InsecureItems += $_ }
}

# B. Scan for unfinished browser downloads (*.crdownload)
$CrDownloadFiles = Get-ChildItem -Path $TargetWorkspace -Filter "*.crdownload" -File -Recurse -ErrorAction SilentlyContinue
if ($CrDownloadFiles) {
    Write-Host "[!] Detected $($CrDownloadFiles.Count) unfinished browser download files (*.crdownload)." -ForegroundColor Yellow
    $CrDownloadFiles | ForEach-Object { $InsecureItems += $_ }
}

# C. Scan for oversized log files (*.log)
$LargeLogs = Get-ChildItem -Path $TargetWorkspace -Filter "*.log" -File -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.Length -ge 5MB }
if ($LargeLogs) {
    Write-Host "[!] Detected $($LargeLogs.Count) oversized log files (> 5MB)." -ForegroundColor Yellow
    $LargeLogs | ForEach-Object { $InsecureItems += $_ }
}

# 3. Action / Execution Phase
if ($InsecureItems.Count -gt 0) {
    Write-Host "----------------------------------------------------------------------" -ForegroundColor Gray
    Write-Host "[*] Staging sanitization operations..." -ForegroundColor Cyan

    foreach ($item in $InsecureItems) {
        $sizeMB = [math]::Round($item.Length / 1MB, 2)
        $relPath = Resolve-Path $item.FullName -Relative

        # Check if the file is tracked in Git
        $gitTracked = $false
        if (Get-Command git -ErrorAction SilentlyContinue) {
            $gitCheck = git ls-files --error-unmatch $item.FullName 2>$null
            if ($LastExitCode -eq 0) {
                $gitTracked = $true
            }
        }

        if ($gitTracked) {
            Write-Host "    [GIT-TRACKED] $relPath ($sizeMB MB)" -ForegroundColor Red
            Write-Host "    -> To remove from Git indexing but keep on disk, run:" -ForegroundColor DarkGray
            Write-Host "       git rm --cached `"$relPath`"" -ForegroundColor DarkGreen
            Write-Host "    -> To purge completely from repository history, use filter-repo:" -ForegroundColor DarkGray
            Write-Host "       git filter-repo --path `"$relPath`" --invert-paths --force" -ForegroundColor DarkGreen
        } else {
            # Untracked - safe to delete if user confirms
            $ConfirmDelete = $Force
            if (-not $ConfirmDelete) {
                $Prompt = Read-Host "    -> Delete untracked asset '$relPath' ($sizeMB MB)? [Y/N]"
                if ($Prompt -eq 'Y' -or $Prompt -eq 'y') {
                    $ConfirmDelete = $true
                }
            }

            if ($ConfirmDelete) {
                try {
                    Remove-Item -Path $item.FullName -Force -ErrorAction Stop
                    Write-Host "    [CLEANED] Successfully purged: $relPath" -ForegroundColor Green
                } catch {
                    Write-Host "    [ERROR] Failed to delete $relPath: $_" -ForegroundColor Red
                }
            } else {
                Write-Host "    [SKIPPED] Kept untracked asset: $relPath" -ForegroundColor Yellow
            }
        }
    }
} else {
    Write-Host "[+] SUCCESS: No targeted temporary downloads, WAL logs, or bloated log structures detected." -ForegroundColor Green
}

Write-Host "======================================================================" -ForegroundColor Blue
Write-Host "     SANITIZATION SUMMARY COMPLETE. WORKSPACE OPTIMIZED." -ForegroundColor Blue
Write-Host "======================================================================" -ForegroundColor Blue
