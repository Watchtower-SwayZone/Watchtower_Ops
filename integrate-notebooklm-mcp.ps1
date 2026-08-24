<#
.SYNOPSIS
    Project Watchtower: Google Antigravity CLI and NotebookLM MCP Bridge Installer.
.DESCRIPTION
    Automates the installation, configuration, and registration of the NotebookLM MCP Bridge
    for the Google Antigravity CLI (agy). It verifies runtime dependencies, installs the 
    bridge package, and updates the global mcp_config.json configuration.
.EXAMPLE
    .\integrate-notebooklm-mcp.ps1
#>

# Operational Config
$ConfigDir = Join-Path $env:USERPROFILE ".gemini\config"
$ConfigFile = Join-Path $ConfigDir "mcp_config.json"

Write-Host "=== PROJECT WATCHTOWER: NOTEBOOKLM MCP BRIDGE SYSTEM INTEGRATOR ===" -ForegroundColor Cyan

# 1. Dependency Validation
Write-Host "[*] Checking runtime environment dependencies..." -ForegroundColor Gray
$HasNode = $null -ne (Get-Command npm -ErrorAction SilentlyContinue)
$HasPython = $null -ne (Get-Command pip -ErrorAction SilentlyContinue)

if (-not $HasNode -and -not $HasPython) {
    Write-Error "CRITICAL: Neither Node.js (npm) nor Python (pip) was detected on this system. Ingesting tools requires a package manager."
    Exit 1
}

# 2. Package Installation Loop
$Installed = $false
if ($HasNode) {
    Write-Host "[*] Node.js environment detected. Deploying bridge via npm..." -ForegroundColor Gray
    try {
        npm install -g notebooklm-mcp-cli
        $Installed = $true
        Write-Host "[+] Successfully installed notebooklm-mcp-cli via npm." -ForegroundColor Green
    } catch {
        Write-Host "[!] npm installation failed. Falling back to Python pip if available..." -ForegroundColor Yellow
    }
}

if (-not $Installed -and $HasPython) {
    Write-Host "[*] Deploying bridge via pip..." -ForegroundColor Gray
    try {
        pip install notebooklm-mcp-cli
        $Installed = $true
        Write-Host "[+] Successfully installed notebooklm-mcp-cli via pip." -ForegroundColor Green
    } catch {
        Write-Error "CRITICAL: Failed to install notebooklm-mcp-cli via pip."
        Exit 1
    }
}

if (-not $Installed) {
    Write-Error "CRITICAL: Installation failed. Ensure your network interfaces have outbound connectivity or run as Administrator."
    Exit 1
}

# 3. Directory and Configuration Seeding
if (-not (Test-Path $ConfigDir)) {
    Write-Host "[*] Seeding global Gemini config directory at: $ConfigDir" -ForegroundColor Gray
    New-Item -ItemType Directory -Path $ConfigDir -Force | Out-Null
}

$McpConfig = @{ mcpServers = @{} }

if (Test-Path $ConfigFile) {
    Write-Host "[*] Existing mcp_config.json identified. Performing surgical injection..." -ForegroundColor Gray
    try {
        $RawJson = Get-Content -Path $ConfigFile -Raw -ErrorAction SilentlyContinue
        if (-not [string]::IsNullOrWhiteSpace($RawJson)) {
            $McpConfig = ConvertFrom-Json $RawJson
        }
    } catch {
        Write-Host "[!] Warning: Existing mcp_config.json was unparseable. Re-initializing template." -ForegroundColor Yellow
    }
}

# Ensure structural properties exist
if (-not $McpConfig.mcpServers) {
    # If the root object is not structured as expected, initialize a fresh one
    $McpConfigObject = [PSCustomObject]@{
        mcpServers = [ordered]@{}
    }
} else {
    $McpConfigObject = $McpConfig
}

# Append the NotebookLM bridge server using the modern 'serverUrl' schema if remote or 'command' for stdio
$NotebookLMServer = [ordered]@{
    "command" = "nlm"
    "args"    = @("mcp-server")
}

# Add or override the notebooklm property
if ($McpConfig.mcpServers -eq $null) {
    $McpConfig.mcpServers = [PSCustomObject]@{}
}
$McpConfig.mcpServers | Add-Member -MemberType NoteProperty -Name "notebooklm" -Value $NotebookLMServer -Force -ErrorAction SilentlyContinue

# Serialize and save to disk
$JsonPayload = $McpConfig | ConvertTo-Json -Depth 10
[System.IO.File]::WriteAllText($ConfigFile, $JsonPayload)
Write-Host "[+] mcp_config.json updated successfully at: $ConfigFile" -ForegroundColor Green

# 4. Interactive Authentication Instructions
Write-Host "`n=== COMPLETED SYSTEM INGESTION ===" -ForegroundColor Green
Write-Host "To complete authentication and link your secure context:" -ForegroundColor Yellow
Write-Host "  1. Run this command in your terminal to log in to your Google Account:" -ForegroundColor White
Write-Host "     nlm login" -ForegroundColor Cyan
Write-Host "  2. Launch your Antigravity environment by executing:" -ForegroundColor White
Write-Host "     agy" -ForegroundColor Cyan
Write-Host "  3. Open the MCP manager inside agy using:" -ForegroundColor White
Write-Host "     /mcp" -ForegroundColor Cyan
Write-Host "  4. Instruct your terminal agent to query your sources natively:" -ForegroundColor White
Write-Host "     'Query my Notebook Swayzone notebook using MCP and list the active baselines.'" -ForegroundColor Gray
