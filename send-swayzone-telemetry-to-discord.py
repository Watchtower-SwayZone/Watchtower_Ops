import os
import re
import sys
import requests
from datetime import datetime

# SwayZone Operations Paths
SCRIPT_DIR = r"D:\SwayZone_Ops"
LOG_FILE = os.path.join(SCRIPT_DIR, "telemetry_boot_log.txt")
PLOT_FILE = os.path.join(SCRIPT_DIR, "telemetry_performance_trend.png")

def get_latest_metrics():
    """Parses the telemetry log to extract the absolute latest GFLOPS and Temp."""
    if not os.path.exists(LOG_FILE):
        return None
        
    gflops_pattern = re.compile(r"Vector Math:\s+([\d.]+)\s+GFLOPS")
    temp_pattern = re.compile(r"CPU Temp:\s+([\d.]+)\s*°C")
    timestamp_pattern = re.compile(r"\[([\d\-:\s]+)\]")
    
    latest_timestamp = "N/A"
    latest_gflops = "N/A"
    latest_temp = "N/A"
    
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            for line in f:
                # Find timestamp
                ts_match = timestamp_pattern.search(line)
                if ts_match:
                    latest_timestamp = ts_match.group(1)
                
                # Find metrics
                gf_match = gflops_pattern.search(line)
                if gf_match:
                    latest_gflops = gf_match.group(1)
                    
                temp_match = temp_pattern.search(line)
                if temp_match:
                    latest_temp = temp_match.group(1)
    except Exception as e:
        print(f"[ERROR] Failed to read telemetry log: {e}")
        
    return {
        "timestamp": latest_timestamp,
        "gflops": latest_gflops,
        "temp": latest_temp
    }

def send_telemetry():
    print("[SYSTEM] Reading secure environment parameters...")
    webhook_url = os.environ.get("SWAYZONE_WEBHOOK_URL")
    
    if not webhook_url:
        print("[FAIL] Secure environment variable 'SWAYZONE_WEBHOOK_URL' is not set.")
        print("[ACTION] Please define SWAYZONE_WEBHOOK_URL in your system environment.")
        sys.exit(1)
        
    metrics = get_latest_metrics()
    if not metrics:
        metrics = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "gflops": "Calibration Baseline",
            "temp": "Calibration Baseline"
        }
        
    print(f"[SYSTEM] Compiling telemetry payload for Discord...")
    
    # Configure Discord rich embeds
    payload = {
        "embeds": [
            {
                "title": "⚡ SwayZone Host Live Telemetry Report",
                "description": f"Headless performance audit triggered successfully on user logon/system boot.\n\n**Host OS Platform:** Windows (OptiPlex Host)\n**Log Timeline:** `{metrics['timestamp']}`",
                "color": 112712,  # Cyber Cyan (0x01b848 in decimal)
                "fields": [
                    {
                        "name": "📊 Raw Compute Velocity",
                        "value": f"`{metrics['gflops']} GFLOPS`",
                        "inline": True
                    },
                    {
                        "name": "🌡️ CPU Core Temperature",
                        "value": f"`{metrics['temp']} °C`",
                        "inline": True
                    }
                ],
                "footer": {
                    "text": "SwayZone Headless APM Daemon • Zero-Maintenance Architecture"
                },
                "image": {
                    "url": "attachment://telemetry_performance_trend.png"
                }
            }
        ]
    }
    
    files = {}
    if os.path.exists(PLOT_FILE):
        print(f"[SYSTEM] Attaching visual telemetry plot: {PLOT_FILE}")
        files = {
            "file": ("telemetry_performance_trend.png", open(PLOT_FILE, "rb"), "image/png")
        }
    else:
        print("[WARNING] Visual telemetry plot not found. Sending text-only embed payload.")
        
    try:
        if files:
            # When attaching a file with embeds, Discord expects payload_json to carry the JSON structure
            response = requests.post(
                webhook_url,
                data={"payload_json": json.dumps(payload)},
                files=files
            )
        else:
            response = requests.post(
                webhook_url,
                json=payload
            )
            
        if response.status_code in [200, 204]:
            print("[SUCCESS] Telemetry report successfully dispatched to Discord channel!")
        else:
            print(f"[FAIL] Discord API returned status code {response.status_code}: {response.text}")
    except Exception as e:
        print(f"[ERROR] Failed to establish communication with Discord gateway: {e}")

if __name__ == "__main__":
    import json  # Imported locally to avoid runtime collisions if not used
    send_telemetry()
