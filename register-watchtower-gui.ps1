$ErrorActionPreference = "Stop"

$TaskName = "Watchtower_C2_GUI"
$ActionPath = "C:\Users\Lance\AppData\Local\Programs\Python\Python312\python.exe"
$ActionArguments = "-m streamlit run D:\Watchtower_Ops\watchtower_gui.py --server.port 8080 --server.address 127.0.0.1 --server.headless true"
$WorkingDirectory = "D:\Watchtower_Ops"

Write-Host "[*] Checking for existing Watchtower_C2_GUI scheduled task..."
$existingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue

if ($null -ne $existingTask) {
    Write-Host "[!] Stale registration found. Unregistering..."
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Host "[+] Unregistered stale task."
}

Write-Host "[*] Building Scheduled Task actions and triggers..."

# Run as Built-in Administrators to avoid plaintext password requirements
$Principal = New-ScheduledTaskPrincipal -GroupId "BUILTIN\Administrators" -RunLevel Highest
$Action = New-ScheduledTaskAction -Execute $ActionPath -Argument $ActionArguments -WorkingDirectory $WorkingDirectory
$Trigger = New-ScheduledTaskTrigger -AtLogOn

# Configure Self-Healing / Restarts
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit 0

Write-Host "[*] Registering Watchtower C2 persistent background service..."
Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Principal $Principal -Settings $Settings -Description "Project Watchtower C2 Dashboard Background Service" | Out-Null

Write-Host "[+] Success! The C2 dashboard is now registered."
Write-Host "[*] Starting the service immediately..."
Start-ScheduledTask -TaskName $TaskName

Start-Sleep -Seconds 5
Write-Host "[+] Service launched. The Watchtower GUI will now be available at http://127.0.0.1:8080 upon every logon."
