# [ENVIRONMENT: Windows PowerShell 5.1+ / Core]
# [PATH: D:\SwayZone_Ops\sz.ps1]
# [ROLE: SwayZone Command Router & Telemetry Gate]

param (
    [Parameter(Mandatory=$false)][string]$Command,
    [Parameter(Mandatory=$false)][string]$Target
)

$WorkspaceRoot = "D:\SwayZone_Ops"
$VenvPath = "$WorkspaceRoot\.venv"
$LogPath = "$WorkspaceRoot\C2_Activity.log"

function Write-SzHeader {
    Write-Host @"
======================================================
         SWAYZONE COMMAND CENTER: TACTICAL CLI
======================================================
"@ -ForegroundColor Cyan
}

function Assert-Airlock {
    if (!(Test-Path -Path "$VenvPath\Scripts\Activate.ps1")) {
        Write-Host "[-] CRITICAL: Sterile virtual environment missing at $VenvPath." -ForegroundColor Red
        Write-Host "[*] Run '.\sz.ps1 init' to bootstrap the airlock environment." -ForegroundColor Yellow
        return $false
    }
    return $true
}

switch ($Command) {
    "init" {
        Write-SzHeader
        Write-Host "[*] Initializing SwayZone Airlock Workspace..." -ForegroundColor Yellow
        
        if (!(Test-Path -Path $VenvPath)) {
            Write-Host "[*] Creating fresh virtual environment..." -ForegroundColor Cyan
            python -m venv $VenvPath
        }

        Write-Host "[*] Activating airlock and verifying package dependencies..." -ForegroundColor Cyan
        & "$VenvPath\Scripts\Activate.ps1"

        # Explicitly install modern telemetry dependencies inside the venv
        $Dependencies = @("samsungtvws", "wakeonlan", "streamlit", "matplotlib", "nest_asyncio", "requests", "wakeonlan")
        foreach ($Pkg in $Dependencies) {
            Write-Host "[*] Securing package target: $Pkg..." -ForegroundColor Cyan
            pip install $Pkg --quiet --disable-pip-version-check
        }

        Write-Host "[+] SUCCESS: Airlock initialized. Dependencies secured." -ForegroundColor Green
    }

    "run" {
        if (-not (Assert-Airlock)) { exit 1 }
        
        if ([string]::IsNullOrEmpty($Target)) {
            Write-Host "[-] ERROR: Run command requires a script target. Usage: .\sz.ps1 run sz_auto_pair.py" -ForegroundColor Red
            exit 1
        }

        $ScriptPath = Join-Path $WorkspaceRoot $Target
        if (!(Test-Path -Path $ScriptPath)) {
            Write-Host "[-] ERROR: Script not found: $ScriptPath" -ForegroundColor Red
            exit 1
        }

        Write-Host "[*] Loading payload into magazine: $Target..." -ForegroundColor Cyan
        Write-Host "[*] Executing unbuffered payload within sterile environment..." -ForegroundColor Yellow
        
        # Enable unbuffered Python output natively
        $env:PYTHONUNBUFFERED = "1"
        
        # Dynamically activate and run the script in one command block
        & "$VenvPath\Scripts\Activate.ps1"
        python -u $ScriptPath
    }

    "status" {
        Write-SzHeader
        Write-Host "[*] Running Systemic Infrastructure Audit..." -ForegroundColor Cyan
        
        # 1. Check C: Drive Storage Ceiling
        $Disk = Get-CimInstance -ClassName Win32_LogicalDisk -Filter "DeviceID='C:'"
        $C_Free = [Math]::Round($Disk.FreeSpace / 1GB, 2)
        if ($C_Free -lt 14.0) {
            Write-Host "  [!] C: DRIVE STORAGE: CRITICAL WEAKNESS ($C_Free GB remaining - Under 14GB Redline!)" -ForegroundColor Red
        } else {
            Write-Host "  [+] C: DRIVE STORAGE: CLEAR ($C_Free GB remaining)" -ForegroundColor Green
        }

        # 2. Check Hyper-V Network Services
        $Hns = Get-Service hns -ErrorAction SilentlyContinue
        if ($Hns -and $Hns.Status -eq "Running") {
            Write-Host "  [+] HYPER-V NETWORKING (HNS): ONLINE" -ForegroundColor Green
        } else {
            Write-Host "  [-] HYPER-V NETWORKING (HNS): OFFLINE (Run 'Start-Service hns')" -ForegroundColor Red
        }

        # 3. Check Local Port Bindings
        $Ports = @(8001, 8501, 8502, 11434)
        foreach ($Port in $Ports) {
            $Binding = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
            if ($Binding) {
                $Proc = Get-Process -Id $Binding.OwningProcess -ErrorAction SilentlyContinue
                Write-Host "  [+] PORT $Port: ACTIVE (PID: $($Binding.OwningProcess) [$($Proc.Name)])" -ForegroundColor Green
            } else {
                Write-Host "  [-] PORT $Port: INACTIVE" -ForegroundColor Yellow
            }
        }
    }

    Default {
        Write-SzHeader
        Write-Host "Usage Parameters:" -ForegroundColor Yellow
        Write-Host "  .\sz.ps1 init           - Bootstrap the virtual environment and install dependencies" -ForegroundColor Gray
        Write-Host "  .\sz.ps1 run <script>   - Auto-activate .venv and execute target script" -ForegroundColor Gray
        Write-Host "  .\sz.ps1 status         - Audit storage thresholds, networking, and ports" -ForegroundColor Gray
    }
}
