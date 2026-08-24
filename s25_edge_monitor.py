import time
import subprocess
import re
import os
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# ====================================================================
# CONFIGURATION CONSTANTS
# ====================================================================
DEVICE_IP = "192.168.68.109"  # S25 Edge Node IP
ADB_PORT = "5555"             # Wireless ADB port
POLL_INTERVAL = 10            # Telemetry loop interval in seconds

# InfluxDB Configuration
INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN", "your-super-secret-influx-token")
INFLUX_ORG = os.getenv("INFLUX_ORG", "watchtower")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "watchtower")

# ====================================================================
# ADB TELEMETRY EXTRACTION
# ====================================================================
def run_adb_cmd(cmd):
    """Executes an ADB command targeting the S25 Edge node."""
    target = f"{DEVICE_IP}:{ADB_PORT}"
    full_cmd = ["adb", "-s", target] + cmd
    try:
        result = subprocess.run(full_cmd, capture_output=True, text=True, timeout=5)
        if result.returncode != 0:
            return None, result.stderr
        return result.stdout.strip(), None
    except subprocess.TimeoutExpired:
        return None, "Timeout"
    except Exception as e:
        return None, str(e)

def connect_device():
    """Establishes active wireless ADB socket binding."""
    target = f"{DEVICE_IP}:{ADB_PORT}"
    print(f"[*] Attempting ADB socket connection to S25 Edge ({target})...")
    stdout, stderr = run_adb_cmd(["connect", target])
    if stdout and "connected" in stdout:
        print("[+] Wireless ADB Connection: ESTABLISHED")
        return True
    print(f"[-] ADB Connection Failed: {stderr or stdout}")
    return False

def get_battery_metrics():
    """Extracts raw battery temperature and charge level via dumpsys."""
    stdout, err = run_adb_cmd(["shell", "dumpsys", "battery"])
    if err or not stdout:
        return None
    
    metrics = {}
    # Extract temperature (reported in tenths of a degree Celsius, e.g. 352 -> 35.2 C)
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
    # Read active process/CPU percentage overview
    stdout, err = run_adb_cmd(["shell", "dumpsys", "cpuinfo"])
    if err or not stdout:
        return None
        
    metrics = {}
    # Extract total CPU usage percentage
    total_match = re.search(r"(\d+)%\s+TOTAL", stdout)
    if total_match:
        metrics["total_load"] = float(total_match.group(1))
        
    # Read core scaling frequencies to detect aggressive throttling (if permitted by SELinux)
    # We attempt to read the active frequency of Core 0 as a baseline representation
    freq_out, freq_err = run_adb_cmd(["shell", "cat", "/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"])
    if freq_out and freq_out.isdigit():
        metrics["core0_freq_mhz"] = float(freq_out) / 1000.0
        
    return metrics

# ====================================================================
# MAIN MONITORING LOOP
# ====================================================================
def main():
    print("====================================================================")
    print(" PROJECT WATCHTOWER: S25 EDGE COGNITIVE MONITORING DAEMON")
    print("====================================================================")
    
    # Initialize InfluxDB Client
    try:
        client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
        write_api = client.write_api(write_options=SYNCHRONOUS)
        print("[+] InfluxDB Client: INITIALIZED")
    except Exception as e:
        print(f"[-] Failed to bind InfluxDB Client: {e}")
        return

    # Connection Loop
    while not connect_device():
        time.sleep(5)

    print(f"[*] Starting telemetry polling loop (Interval: {POLL_INTERVAL}s)...")
    
    try:
        while True:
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
