# [ENVIRONMENT: OPTIPLEX 3050 | HOST OS | D:\SwayZone_Ops]
# [PATH: D:\SwayZone_Ops\sz_cron_telemetry.py]
# [ROLE: TELEMETRY CRON DAEMON & HIGH-LATENCY DISCORD ALERTER]

import os
import sys
import re
import time
import subprocess
import urllib.request
import json
from datetime import datetime

# Workspace Configuration
WORKSPACE_DIR = r"D:\SwayZone_Ops"
ENV_PATH = os.path.join(WORKSPACE_DIR, ".env")
PS_SCRIPT_PATH = os.path.join(WORKSPACE_DIR, "sz_ping_test.ps1")

# Default Webhook fallback
DEFAULT_WEBHOOK = "https://discord.com/api/webhooks/1539627672538316870/ayODmSdGTaAzpi0cGSpxTmdCtHXNbQCJ_jfn2bIUOSg886kFufYsU9cySbqWG3keJpsQ"

# Threshold Constraints
LATENCY_THRESHOLD_MS = 1500.0  # 1.5 seconds warning limit
POLL_INTERVAL_SECONDS = 60      # Execute every 60 seconds

def load_env_webhook():
    """Parses .env securely, checking for override tokens first to maintain ZDR."""
    webhook = DEFAULT_WEBHOOK
    if os.path.exists(ENV_PATH):
        try:
            with open(ENV_PATH, "r", encoding="utf-8-sig") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("#") or not line:
                        continue
                    if "=" in line:
                        key, val = line.split("=", 1)
                        if key.strip() == "DISCORD_WEBHOOK_URL":
                            webhook = val.strip().strip("'").strip('"')
                            break
        except Exception as e:
            sys.stderr.write(f"[-] Failed to parse .env for webhook token: {e}\n")
    return webhook

def send_discord_alert(webhook_url, state, latency, details, color):
    """Dispatches a structured high-fidelity rich embed to the Discord HUD."""
    timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    payload = {
        "username": "SwayZone Telemetry Watchdog",
        "avatar_url": "https://raw.githubusercontent.com/wonderwhy-er/DesktopCommanderMCP/main/icon.png",
        "embeds": [
            {
                "title": f"🛰️ Cognitive Ingress Alert: {state}",
                "description": (
                    f"### 📡 COGNITIVE LATENCY BOUNDARY BREACH\n\n"
                    f"**System State:** `{state}`\n"
                    f"**Measured Latency:** `{latency} ms`\n\n"
                    f"**Detailed Diagnostics:**\n{details}"
                ),
                "color": color,
                "timestamp": timestamp,
                "footer": {
                    "text": "OptiPlex 3050 Node | Sovereign Telemetry Daemon",
                    "icon_url": "https://cdn.jsdelivr.net/npm/simple-icons@v7/icons/knowledgebase.svg"
                }
            }
        ]
    }
    
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            webhook_url,
            data=data,
            headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            pass
    except Exception as e:
        sys.stderr.write(f"[-] Failed to dispatch Discord notification: {e}\n")

def parse_powershell_output(stdout_text):
    """Surgically extracts latency and status metrics using regex patterns."""
    latency_match = re.search(r"Latency:\s*([\d\.]+)\s*ms", stdout_text)
    status_match = re.search(r"Status:\s*(\w+)", stdout_text)
    
    latency = float(latency_match.group(1)) if latency_match else 0.0
    status = status_match.group(1) if status_match else "FAILED"
    return status, latency

def monitor_loop():
    print("======================================================")
    print(" [#] SWAYZONE TELEMETRY CRON DAEMON INITIALIZED")
    print("======================================================")
    print(f"[*] Target Probe: {PS_SCRIPT_PATH}")
    print(f"[*] Threshold: {LATENCY_THRESHOLD_MS} ms | Interval: {POLL_INTERVAL_SECONDS}s")
    
    webhook_url = load_env_webhook()
    last_state = "NOMINAL"  # Track state changes to prevent alert spamming

    while True:
        try:
            # Execute the diagnostic probe PowerShell script
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", PS_SCRIPT_PATH],
                capture_output=True,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            stdout_text = result.stdout
            status, latency = parse_powershell_output(stdout_text)
            
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Probe Complete. Status: {status} | Latency: {latency} ms")
            
            current_state = "NOMINAL"
            color = 65280  # Green
            details = ""
            
            if status == "FAILED" or result.returncode != 0:
                current_state = "OFFLINE"
                color = 16711680  # Red
                details = f"⚠️ **Service Unreachable!**\nPowerShell diagnostic execution failed.\n\n*Error Log:* \n```\n{result.stderr if result.stderr else stdout_text}\n```"
            elif latency >= LATENCY_THRESHOLD_MS:
                current_state = "HIGH_LATENCY"
                color = 16753920  # Orange
                details = (
                    f"⚠️ **Inference Speed Degraded!**\n"
                    f"The local LLM response time crossed the safety threshold of `{LATENCY_THRESHOLD_MS} ms`.\n"
                    f"This indicates active thread starvation on the i5-7500T CPU cores."
                )
                
            # State Machine: Only trigger notifications on state transitions
            if current_state != last_state:
                if current_state == "HIGH_LATENCY":
                    send_discord_alert(webhook_url, "LATENCY DEGRADED", latency, details, color)
                elif current_state == "OFFLINE":
                    send_discord_alert(webhook_url, "SERVICE OFFLINE", latency, details, color)
                elif current_state == "NOMINAL" and last_state in ["HIGH_LATENCY", "OFFLINE"]:
                    # Dispatch Recovery Notice
                    details = "🟢 **Core Intelligence Response Restored.**\nInference latency has dropped back below safety thresholds."
                    send_discord_alert(webhook_url, "RECOVERED / NOMINAL", latency, details, color)
                
                last_state = current_state
                
        except Exception as e:
            sys.stderr.write(f"[-] Telemetry Cron loop encountered execution failure: {e}\n")
            
        time.sleep(POLL_INTERVAL_SECONDS)

if __name__ == "__main__":
    monitor_loop()