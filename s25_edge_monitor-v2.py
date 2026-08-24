import time
import subprocess
import re
import os
import atexit
import signal
import sys
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# ====================================================================
# CONFIGURATION CONSTANTS
# ====================================================================
TARGET_DEVICE = sys.argv[1] if len(sys.argv) > 1 else "192.168.68.109:5555"
POLL_INTERVAL = 10            # Telemetry loop interval in seconds

# InfluxDB Configuration
INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "your-super-secret-influx-token")
INFLUX_ORG = os.getenv("INFLUX_ORG", "watchtower")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "watchtower")

# ====================================================================
# WAKE STATE ENFORCEMENT & TERMINATION HANDLERS
# ====================================================================
def release_wse_override():
    """Autonomously restores physical battery telemetry upon daemon termination."""
    print(f"\n[*] DAEMON HALT: Releasing S25 Doze suppression on {TARGET_DEVICE}...")
    subprocess.run(
        ["D:\\scoop\\apps\\adb\\current\\platform-tools\\adb.exe", "-s", TARGET_DEVICE, "shell", "dumpsys", "battery", "reset"], 
        capture_output=True, 
        text=True
    )

# 1. Bind termination traps
atexit.register(release_wse_override)

# 2. Map OS signals to trigger atexit cleanly
def signal_handler(signum, frame):
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# ====================================================================
# ADB TELEMETRY EXTRACTION
# ====================================================================
def run_adb_cmd(cmd):
    """Executes an ADB command targeting the S25 Edge node."""
    full_cmd = ["D:\\scoop\\apps\\adb\\current\\platform-tools\\adb.exe", "-s", TARGET_DEVICE] + cmd
    try:
        result = subprocess.run(full_cmd, capture_output=True, text=True, timeout=5)
        if result.returncode != 0:
            return None, result.stderr.strip() or result.stdout.strip()
        return result.stdout.strip(), None
    except subprocess.TimeoutExpired:
        return None, "Timeout"
    except Exception as e:
        return None, str(e)

def enforce_wake_state():
    """Injects keyevents and battery simulations to bypass Android Doze Mode."""
    print("[*] Enforcing Wake State and suppressing Doze Mode...")
    # Inject screen wakeup
    run_adb_cmd(["shell", "input", "keyevent", "224"])
    # Suppress Doze mode via battery state spoofing
    run_adb_cmd(["shell", "dumpsys", "battery", "set", "usb", "1"])
    run_adb_cmd(["shell", "dumpsys", "battery", "set", "status", "2"])
    print("[+] S25 Edge forcibly transitioned to active state.")

def connect_device():
    """Establishes active wireless ADB socket binding and enforces WSE."""
    print(f"[*] Attempting ADB socket connection to S25 Edge ({TARGET_DEVICE})...")
    # Clean previous hung socket states
    subprocess.run(["D:\\scoop\\apps\\adb\\current\\platform-tools\\adb.exe", "disconnect", TARGET_DEVICE], capture_output=True)
    
    # Execute connect directly without the -s flag (device is not connected yet)
    try:
        result = subprocess.run(
            ["D:\\scoop\\apps\\adb\\current\\platform-tools\\adb.exe", "connect", TARGET_DEVICE], 
            capture_output=True, 
            text=True, 
            timeout=5
        )
        
        stdout_text = result.stdout.strip()
        stderr_text = result.stderr.strip()
        
        if "connected to" in stdout_text.lower() or "already connected" in stdout_text.lower():
            print("[+] S25 Edge Connection Established.")
            
            # WSE Execution
            print("[+] Deploying WSE Override (Wake State Enforcement)...")
            subprocess.run(["D:\\scoop\\apps\\adb\\current\\platform-tools\\adb.exe", "-s", TARGET_DEVICE, "shell", "dumpsys", "battery", "set", "usb", "1"], capture_output=True)
            subprocess.run(["D:\\scoop\\apps\\adb\\current\\platform-tools\\adb.exe", "-s", TARGET_DEVICE, "shell", "input", "keyevent", "224"], capture_output=True)
            return True
        else:
            print(f"[-] ADB Connection Failed: {stdout_text or stderr_text}")
            return False
            
    except subprocess.TimeoutExpired:
        print("[-] ADB Connection Failed: Timeout")
        return False
    except Exception as e:
        print(f"[-] ADB Connection Failed: {str(e)}")
        return False

def get_battery_metrics():
    """Extracts raw battery temperature and charge level via dumpsys."""
    stdout, err = run_adb_cmd(["shell", "dumpsys", "battery"])
    if err or not stdout:
        return None
    
    metrics = {}
    temp_match = re.search(r"temperature:\s+(\d+)", stdout)
    if temp_match:
        metrics["temperature"] = float(temp_match.group(1)) / 10.0
        
    level_match = re.search(r"level:\s+(\d+)", stdout)
    if level_match:
        metrics["level"] = int(level_match.group(1))
        
    voltage_match = re.search(r"voltage:\s+(\d+)", stdout)
    if voltage_match:
        metrics["voltage"] = int(voltage_match.group(1)) # In mV
        
    return metrics

def get_cpu_metrics():
    """Extracts CPU load and active throttling indicators."""
    stdout, err = run_adb_cmd(["shell", "dumpsys", "cpuinfo"])
    if err or not stdout:
        return None
        
    metrics = {}
    total_match = re.search(r"(\d+)%\s+TOTAL", stdout)
    if total_match:
        metrics["total_load"] = float(total_match.group(1))
        
    freq_out, freq_err = run_adb_cmd(["shell", "cat", "/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"])
    if freq_out and freq_out.isdigit():
        metrics["core0_freq_mhz"] = float(freq_out) / 1000.0
        
    return metrics

# ====================================================================
# MAIN MONITORING LOOP
# ====================================================================
def main():
    print("====================================================================")
    print(" PROJECT WATCHTOWER: S25 EDGE COGNITIVE MONITORING DAEMON V2")
    print("====================================================================")
    
    # Initialize InfluxDB Client
    try:
        client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
        write_api = client.write_api(write_options=SYNCHRONOUS)
        print("[+] InfluxDB Client: INITIALIZED")
    except Exception as e:
        print(f"[-] Failed to bind InfluxDB Client: {e}")
        return

    print(f"[*] Starting telemetry polling loop (Interval: {POLL_INTERVAL}s)...")
    
    try:
        while True:
            # Check connection / force wake state if lost
            if not connect_device():
                time.sleep(5)
                continue

            battery = get_battery_metrics()
            cpu = get_cpu_metrics()
            
            points = []
            timestamp = time.time_ns()
            
            if battery:
                points.append(
                    Point("s25_battery")
                    .tag("device_id", DEVICE_IP)
                    .field("temperature", battery.get("temperature", 0.0))
                    .field("level", battery.get("level", 0))
                    .field("voltage", battery.get("voltage", 0))
                    .time(timestamp, WritePrecision.NS)
                )
                print(f"[Telemetry] Battery Temp: {battery.get('temperature')} C | Level: {battery.get('level')}%")
                
            if cpu:
                point = Point("s25_cpu").tag("device_id", DEVICE_IP)
                if "total_load" in cpu:
                    point = point.field("total_load", cpu["total_load"])
                if "core0_freq_mhz" in cpu:
                    point = point.field("core0_freq", cpu["core0_freq_mhz"])
                point = point.time(timestamp, WritePrecision.NS)
                points.append(point)
                print(f"[Telemetry] CPU Load: {cpu.get('total_load', 'N/A')}% | Core0 Freq: {cpu.get('core0_freq_mhz', 'N/A')} MHz")
                
            if points:
                try:
                    write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=points)
                except Exception as db_err:
                    print(f"[-] InfluxDB Write Error: {db_err}")
                    
            time.sleep(POLL_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n[*] S25 Edge monitor daemon shutting down gracefully.")
    finally:
        client.close()

if __name__ == "__main__":
    main()
