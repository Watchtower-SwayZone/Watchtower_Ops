<#
.SYNOPSIS
    PROJECT WATCHTOWER: MCP Standard Stream Isolation and Config Surgery Tool
    Description: Integrates with Gemini / Claude MCP clients and isolates noisy servers to avoid IDE freezes.
    Target: Host OS (OptiPlex Windows 11)
#>

$ErrorActionPreference = "Stop"

# Define local project coordinates
$OpsDir = "D:\Watchtower_Ops"
$WrapperPath = Join-Path $OpsDir "mcp_wrapper.py"
$VenvPython = Join-Path $OpsDir ".venv\Scripts\python.exe"
$GeminiConfigDir = Join-Path $env:USERPROFILE ".gemini\config"
$GeminiConfigPath = Join-Path $GeminiConfigDir "mcp_config.json"

Write-Host "[*] Project Watchtower: Commencing MCP Stream Surgery..." -ForegroundColor Cyan

# 1. Establish project directory sanity
if (-not (Test-Path $OpsDir)) {
    Write-Host "[*] Creating secure Operations directory at $OpsDir..." -ForegroundColor Yellow
    New-Item -ItemType Directory -Path $OpsDir -Force | Out-Null
}

# 2. Write the Stream Interception Wrapper python payload cleanly
Write-Host "[*] Writing standard stream proxy wrapper to: $WrapperPath" -ForegroundColor Yellow
$WrapperPayload = @'
#!/usr/bin/env python3
import sys
import subprocess
import json
import threading

def is_valid_json(line):
    line = line.strip()
    if not line:
        return False
    try:
        json.loads(line)
        return True
    except ValueError:
        return False

def stream_pipe(source_stream, target_stream, is_stdout=False):
    for line in source_stream:
        if not line:
            continue
        if is_stdout:
            if is_valid_json(line):
                target_stream.write(line)
                target_stream.flush()
            else:
                sys.stderr.write(f"[DIVERted LOG] {line}")
                sys.stderr.flush()
        else:
            target_stream.write(line)
            target_stream.flush()

def main():
    if len(sys.argv) < 2:
        sys.stderr.write("[Wrapper Error] No target command specified.\n")
        sys.exit(1)
    cmd_to_run = sys.argv[1:]
    proc = subprocess.Popen(
        cmd_to_run,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1
    )
    def pipe_parent_stdin():
        try:
            for line in sys.stdin:
                proc.stdin.write(line)
                proc.stdin.flush()
        except IOError:
            pass
    stdin_thread = threading.Thread(target=pipe_parent_stdin, daemon=True)
    stdin_thread.start()
    stderr_thread = threading.Thread(target=stream_pipe, args=(proc.stderr, sys.stderr, False), daemon=True)
    stderr_thread.start()
    try:
        stream_pipe(proc.stdout, sys.stdout, is_stdout=True)
    except Exception as e:
        sys.stderr.write(f"[Wrapper Error] Process bridge crash: {str(e)}\n")
    finally:
        proc.terminate()
        sys.exit(proc.wait())

if __name__ == "__main__":
    main()
'@

Set-Content -Path $WrapperPath -Value $WrapperPayload -Encoding utf8

# 3. Handle Gemini / IDE config file patching
if (Test-Path $GeminiConfigPath) {
    Write-Host "[*] Parsing existing configuration file: $GeminiConfigPath" -ForegroundColor Yellow
    $RawJson = Get-Content -Raw -Path $GeminiConfigPath
    $Config = $RawJson | ConvertFrom-Json -Depth 100
    
    # Track mutations
    $Mutated = $false

    if ($null -ne $Config.mcpServers) {
        # Select servers to disable or wrap due to stdout corruption
        $BrokenServers = @('local-chrome-devtools', 'sqlite', 'notebooks', 'visualization')
        
        foreach ($Server in $BrokenServers) {
            if ($null -ne $Config.mcpServers.$Server) {
                Write-Host "[!] Neutralizing protocol-polluting server: $Server" -ForegroundColor Cyan
                $DisabledKey = "_disabled_$Server"
                
                # Move config block
                $Config.mcpServers | Add-Member -MemberType NoteProperty -Name $DisabledKey -Value $Config.mcpServers.$Server -Force
                $Config.mcpServers.PSObject.Properties.Remove($Server)
                $Mutated = $true
            }
        }

        # Select servers to safely wrap with our stream filter (memory and notebooklm cli)
        if ($null -ne $Config.mcpServers.memory) {
            Write-Host "[+] Applying stream proxy isolation to server: memory" -ForegroundColor Green
            # Shift standard command properties
            $OriginalCommand = $Config.mcpServers.memory.command
            $OriginalArgs = $Config.mcpServers.memory.args
            
            # Re-map to the wrapper proxy
            $Config.mcpServers.memory.command = $VenvPython
            $Config.mcpServers.memory.args = @($WrapperPath) + @($OriginalCommand) + $OriginalArgs
            $Mutated = $true
        }

        # Inject / correct the notebooklm local MCP integration cleanly
        if ($null -ne $Config.mcpServers.notebooklm) {
            Write-Host "[+] Securing notebooklm server integration..." -ForegroundColor Green
            $Config.mcpServers.notebooklm.command = $VenvPython
            $Config.mcpServers.notebooklm.args = @(
                $WrapperPath,
                $VenvPython,
                "-m",
                "notebooklm_mcp_cli",
                "sse"
            )
            $Mutated = $true
        }
    }

    if ($Mutated) {
        $CleanJson = ConvertTo-Json -InputObject $Config -Depth 100
        Set-Content -Path $GeminiConfigPath -Value $CleanJson -Encoding utf8
        Write-Host "[+] Config surgery completed successfully!" -ForegroundColor Green
    } else {
        Write-Host "[+] Configurations are already structured cleanly. No surgery required." -ForegroundColor Green
    }

} else {
    Write-Host "[-] Gemini configuration file not discovered at $GeminiConfigPath" -ForegroundColor Red
}

Write-Host "[+] Operation complete! Please restart your IDE to sync standard stream variables cleanly." -ForegroundColor Green
