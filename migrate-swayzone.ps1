<#
.SYNOPSIS
    Project SwayZone Infrastructure Migration and Directory Renaming Script.
.DESCRIPTION
    Automates the transition of the legacy Watchtower C2 environment to the SwayZone designation.
    This script is designed to run directly on the Host OS (Dell OptiPlex 3050 - Windows 11 Professional)
    under administrative credentials. It enforces strict safety boundaries: stopping active container services
    prior to filesystem modifications to prevent locking conflicts and database corruption, performing
    atomic directory relocations, executing recursive string replacement across codebase configurations, 
    and verifying post-migration directory integrity.
.NOTES
    Security Level: OMEGA
    Target Host: Bare-Metal Dell OptiPlex Node (192.168.68.110)
    Operational Directories: D:\SwayZone_Ops, D:\SwayZone_Brain, D:\SwayZone_OSINT
#>

# Enforce strict error handling
$ErrorActionPreference = "Stop"

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "         PROJECT SWAYZONE: INFRASTRUCTURE MIGRATION SYSTEM            " -ForegroundColor Cyan
Write-Host "                        SECURITY LEVEL: OMEGA                         " -ForegroundColor Red
Write-Host "======================================================================" -ForegroundColor Cyan

# -----------------------------------------------------------------------------
# 1. VERIFY ADMINISTRATOR PRIVILEGES
# -----------------------------------------------------------------------------
Write-Host "[*] Checking administrative permissions..." -ForegroundColor Yellow
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Error "[!] CRITICAL ERROR: This script must be run as an Administrator. Re-launch PowerShell with elevated privileges."
    Exit
}
Write-Host "[+] Administrative permissions verified." -ForegroundColor Green

# -----------------------------------------------------------------------------
# 2. DEFINE PATHS AND DESIGNATIONS
# -----------------------------------------------------------------------------
$targetDrive = "D:"
$directories = @(
    @{ Old = "Watchtower_Ops"; New = "SwayZone_Ops" },
    @{ Old = "Watchtower_Brain"; New = "SwayZone_Brain" },
    @{ Old = "WATCHTOWER_OSINT"; New = "SwayZone_OSINT" }
)

# -----------------------------------------------------------------------------
# 3. CONCURRENT PROCESS LOCK PROTECTION & PRE-FLIGHT CHECKS
# -----------------------------------------------------------------------------
Write-Host "`n[*] Running pre-flight infrastructure checks..." -ForegroundColor Yellow

# Verify D: drive availability
if (-not (Test-Path "$targetDrive\")) {
    Write-Error "[!] CRITICAL ERROR: Target drive $targetDrive was not found. Please ensure your portable deployment drive is connected."
    Exit
}

# Resolve target folders that must exist before we can rename them
$validTargets = $true
foreach ($dir in $directories) {
    $oldPath = Join-Path -Path $targetDrive -ChildPath $dir.Old
    $newPath = Join-Path -Path $targetDrive -ChildPath $dir.New
    
    if (Test-Path $newPath) {
        Write-Host "[!] ALERT: Destination directory '$newPath' already exists. The migration may have already run." -ForegroundColor Yellow
        $validTargets = $false
    }
    elseif (-not (Test-Path $oldPath)) {
        Write-Host "[!] WARNING: Legacy source directory '$oldPath' was not found." -ForegroundColor DarkYellow
    }
}

if (-not $validTargets) {
    $response = Read-Host "Would you like to skip folder renaming and proceed strictly with codebase text updates? (Y/N)"
    if ($response -notmatch "^[Yy]") {
        Write-Host "[-] Migration aborted by Operator." -ForegroundColor Red
        Exit
    }
}

# -----------------------------------------------------------------------------
# 4. TEAR DOWN ACTIVE CONTAINERS (PREVENT FILE LOCK & DATA CORRUPTION)
# -----------------------------------------------------------------------------
Write-Host "`n[*] Securing persistence layer..." -ForegroundColor Yellow
Write-Host "[!] MANDATORY OPSEC PROTOCOL: Stopping active Docker containers to prevent file-lock corruption." -ForegroundColor Red

$legacyOpsPath = Join-Path -Path $targetDrive -ChildPath "Watchtower_Ops"
if (Test-Path $legacyOpsPath) {
    Push-Location $legacyOpsPath
    try {
        Write-Host "[*] Executing 'docker compose down --remove-orphans' inside $legacyOpsPath..." -ForegroundColor Yellow
        # Stop compose stack to cleanly close SQLite databases and free up mounts
        docker compose down --remove-orphans
        Write-Host "[+] Active container services stopped cleanly." -ForegroundColor Green
    }
    catch {
        Write-Host "[!] WARNING: Failed to shut down containers using docker compose. Please verify if Docker Desktop is running." -ForegroundColor Yellow
    }
    Pop-Location
} else {
    Write-Host "[*] Legacy Watchtower_Ops folder not found; skipping automated docker compose teardown." -ForegroundColor Yellow
}

# -----------------------------------------------------------------------------
# 5. ATOMIC DIRECTORY RELOCATION
# -----------------------------------------------------------------------------
Write-Host "`n[*] Initiating physical directory migration..." -ForegroundColor Yellow

foreach ($dir in $directories) {
    $oldPath = Join-Path -Path $targetDrive -ChildPath $dir.Old
    $newPath = Join-Path -Path $targetDrive -ChildPath $dir.New
    
    if (Test-Path $oldPath) {
        Write-Host "[*] Relocating '$oldPath' -> '$newPath'..." -ForegroundColor Yellow
        try {
            Rename-Item -Path $oldPath -NewName $dir.New -Force
            Write-Host "[+] Successfully migrated directory to '$newPath'." -ForegroundColor Green
        }
        catch {
            Write-Error "[!] FATAL: Failed to rename '$oldPath'. Ensure no files are currently open in other editors or terminal processes."
            Exit
        }
    }
    else {
        Write-Host "[*] Directory '$oldPath' does not exist; skipping relocation." -ForegroundColor DarkYellow
    }
}

# -----------------------------------------------------------------------------
# 6. RECURSIVE RECONNAISSANCE CODEBASE SEARCH-AND-REPLACE
# -----------------------------------------------------------------------------
Write-Host "`n[*] Injecting SwayZone semantic configurations across the codebase..." -ForegroundColor Yellow

$migratedOpsPath = Join-Path -Path $targetDrive -ChildPath "SwayZone_Ops"
if (Test-Path $migratedOpsPath) {
    Write-Host "[*] Scanning operational codebase at $migratedOpsPath..." -ForegroundColor Yellow
    
    # Target common configuration, composition, and script formats
    $extensions = "*.yml", "*.yaml", "*.env", "*.env.template", "*.py", "*.ps1", "*.sh", "*.md", "*.json"
    $fileList = Get-ChildItem -Path $migratedOpsPath -Recurse -Include $extensions -File | Where-Object { $_.FullName -notmatch "\\venv\\" -and $_.FullName -notmatch "\\\.venv\\" }
    
    Write-Host "[*] Found $($fileList.Count) configuration and codebase files to evaluate." -ForegroundColor Yellow
    
    # We perform case-insensitive substitutions for standard mappings
    $substitutions = @(
        @{ Old = "Watchtower_Ops"; New = "SwayZone_Ops" },
        @{ Old = "Watchtower_Brain"; New = "SwayZone_Brain" },
        @{ Old = "WATCHTOWER_OSINT"; New = "SwayZone_OSINT" },
        @{ Old = "watchtower_app"; New = "swayzone_app" },
        @{ Old = "watchtower_service_acc"; New = "swayzone_service_acc" },
        @{ Old = "Watchtower C2"; New = "SwayZone C2" },
        @{ Old = "watchtower-network"; New = "swayzone-network" },
        @{ Old = "watchtower_recon_db"; New = "swayzone_recon_db" },
        @{ Old = "watchtower_influxdb"; New = "swayzone_influxdb" },
        @{ Old = "watchtower_grafana"; New = "swayzone_grafana" },
        @{ Old = "watchtower_ollama"; New = "swayzone_ollama" }
    )

    $updatedCount = 0
    foreach ($file in $fileList) {
        $content = Get-Content -Raw -Path $file.FullName
        $isModified = $false
        
        foreach ($sub in $substitutions) {
            if ($content -match $sub.Old) {
                # Perform the replacement (case-insensitive matching by default)
                $content = $content -replace $sub.Old, $sub.New
                $isModified = $true
            }
        }
        
        # Handle loose occurrences of "Watchtower" -> "SwayZone" to capture any remaining naming drift
        if ($content -match "Watchtower") {
            $content = $content -replace "Watchtower", "SwayZone"
            $isModified = $true
        }
        if ($content -match "watchtower") {
            $content = $content -replace "watchtower", "swayzone"
            $isModified = $true
        }
        if ($content -match "WATCHTOWER") {
            $content = $content -replace "WATCHTOWER", "SWAYZONE"
            $isModified = $true
        }

        if ($isModified) {
            # Force write the updated file using UTF-8 to preserve syntax
            [System.IO.File]::WriteAllText($file.FullName, $content, [System.Text.Encoding]::UTF8)
            Write-Host "    [+] Updated configurations in: $($file.FullName.Replace($migratedOpsPath, ''))" -ForegroundColor DarkGreen
            $updatedCount++
        }
    }
    Write-Host "[+] Codebase remapping complete. Updated $updatedCount files." -ForegroundColor Green
}
else {
    Write-Host "[!] WARNING: Migrated SwayZone_Ops path not found. Codebase text search and replace skipped." -ForegroundColor Yellow
}

# -----------------------------------------------------------------------------
# 7. POST-MIGRATION SYSTEM INTEGRITY VERIFICATION
# -----------------------------------------------------------------------------
Write-Host "`n[*] Verifying system state and folder remapping..." -ForegroundColor Yellow

$allIntegrityPassed = $true
$operationalPaths = @("SwayZone_Ops", "SwayZone_Brain", "SwayZone_OSINT")

foreach ($path in $operationalPaths) {
    $fullPath = Join-Path -Path $targetDrive -ChildPath $path
    if (Test-Path $fullPath) {
        Write-Host "    [Verification] Directory '$path' verified: ONLINE" -ForegroundColor Green
    }
    else {
        Write-Host "    [Verification] Directory '$path' verified: FAILED / MISSING" -ForegroundColor Red
        $allIntegrityPassed = $false
    }
}

if ($allIntegrityPassed) {
    Write-Host "`n[+] SYSTEM STATUS: NORMAL" -ForegroundColor Green
    Write-Host "[+] SWAYZONE OPERATIONS SYNCHRONIZED SUCCESSFULLY" -ForegroundColor Green
}
else {
    Write-Host "`n[!] SYSTEM STATUS: DEGRADED" -ForegroundColor Red
    Write-Host "[!] One or more critical folders are missing. Please inspect your directory structure." -ForegroundColor Red
}

Write-Host "`n======================================================================" -ForegroundColor Cyan
Write-Host "                 MIGRATION COMPLETED BY EXOCORTEX                     " -ForegroundColor Cyan
Write-Host "              PROTOCOL DISPATCH READY FOR HUD RELOAD                  " -ForegroundColor Yellow
Write-Host "======================================================================" -ForegroundColor Cyan
