#!/usr/bin/env python3
"""
PROJECT WATCHTOWER: HARDENED S25 EDGE MONITOR DAEMON (v3)
Description: Background telemetry collector with automated port-range scanning.
             - Dynamically searches 30000-49999 port range if mDNS fails.
             - Integrates with local InfluxDB & provides failover buffering.
"""

import os
import sys
import time
import socket
import subprocess
import re
import logging
import threading
import queue
from concurrent.futures import ThreadPoolExecutor, as_completed
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# ====================================================================
# CONFIGURATION CONSTANTS
# ====================================================================
S25_EDGE_IP   = "192.168.68.109"
S25_NODE_TAG  = "s25_edge"

INFLUX_URL    = os.getenv("INFLUX_URL", "http://host.docker.internal:8086")
INFLUX_TOKEN  = os.getenv("INFLUX_TOKEN", "your-rotated-dashboard-token")
INFLUX_ORG    = os.getenv("INFLUX_ORG", "watchtower")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "watchtower")

POLL_INTERVAL = 10  # Sweep interval in seconds
LOCK_FILE     = os.path.join(os.getenv("TEMP", "/tmp"), "s25_edge_monitor.lock")
ADB_PATH      = "D:\\scoop\\apps\\adb\\current\\platform-tools\\adb.exe"

# Setup Logger
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [S25_MONITOR_C2] [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("D:/Watchtower_Ops/C2_Activity.log", encoding="utf-8")
    ]
)
logger = logging.getLogger("s25_v3")

# ====================================================================
# SINGLE INSTANCE PROTECTION (PID RECYCLING PREVENTATIVE)
# ====================================================================
class SingleInstanceLock:
    def __init__(self, lock_path):
        self.lock_path = lock_path
        self.lock_file = None

    def acquire(self):
        try:
            self.lock_file = open(self.lock_path, "w")
            self.lock_file.write(f"{os.getpid()}\n")
            self.lock_file.flush()
            if os.name == 'nt':
                import msvcrt
                try:
                    msvcrt.locking(self.lock_file.fileno(), msvcrt.LK_NBLCK, 1)
                except IOError:
                    logger.critical("[-] Twin process detected holding file descriptors. Exiting.")
                    sys.exit(1)
            else:
                import fcntl
                try:
                    fcntl.lockf(self.lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except IOError:
                    logger.critical("[-] Twin process detected holding file descriptors. Exiting.")
                    sys.exit(1)
            logger.info(f"[+] Single-instance lock acquired: {self.lock_path}")
        except Exception as e:
            logger.error(f"[-] Failed to establish process lock boundaries: {e}")
            sys.exit(1)

    def release(self):
        try:
            if self.lock_file:
                self.lock_file.close()
                if os.path.exists(self.lock_path):
                    os.remove(self.lock_path)
        except Exception as e:
            logger.debug(f"Error freeing system lock: {e}")

# ====================================================================
# HIGH-SPEED ASYNC PORT-RANGE SCANNER FALLBACK
# ====================================================================
def check_socket_port(ip, port):
    """Probes a single TCP socket with a highly aggressive local timeout."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.04)  # 40ms timeout optimized for high-speed local Wi-Fi
            if s.connect_ex((ip, port)) == 0:
                return port
    except Exception:
        pass
    return None

def scan_android_adb_port_range(ip):
    """
    Scans the Android 11+ dynamic wireless debugging range (30000-49999).
    Uses a high-concurrency thread pool to complete the search in ~1.5s.
    """
    logger.info(f"[*] mDNS failed. Commencing high-speed TCP sweep of {ip}:...")
    start_time = time.time()
    discovered_port = None
    
    # 200 workers allow high-throughput non-blocking local socket queries
    with ThreadPoolExecutor(max_workers=200) as executor:
        futures = {executor.submit(check_socket_port, ip, port): port for port in range(30000, 50000)}
        for future in as_completed(futures):
            result = future.result()
            if result:
                discovered_port = result
                # Cancel remaining futures to avoid redundant network overhead
                executor.shutdown(wait=False, cancel_futures=True)
                break
                
    elapsed = time.time() - start_time
    if discovered_port:
        logger.info(f"[+] S25 active listening port discovered: {discovered_port} (Scan time: {elapsed:.2f}s)")
    else:
        logger.warning(f"[-] Subnet scan completed in {elapsed:.2f}s. No open debugging interfaces found.")
    return discovered_port

# ====================================================================
# AUTO PORT RESOLUTION (mDNS + SCANNER COMBINED)
# ====================================================================
def discover_s25_wireless_port():
    """Tries to resolve the port via mDNS. If that fails, triggers the fallback port scanner."""
    try:
        m_dns = subprocess.run(
            [ADB_PATH, "mdns", "services"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=3
        )
        if m_dns.returncode == 0:
            pattern = rf"{re.escape(S25_EDGE_IP)}:(\d+)"
            match = re.search(pattern, m_dns.stdout)
            if match:
                port = int(match.group(1))
                logger.info(f"[+] Dynamic port resolved via mDNS: {S25_EDGE_IP}:{port}")
                return port
    except Exception as e:
        logger.error(f"[-] mDNS service query failed: {e}")
        
    # mDNS failed or returned nothing -> Trigger fallback port scanner
    return scan_android_adb_port_range(S25_EDGE_IP)

# ====================================================================
# TELEMETRY ENGINE
# ====================================================================
class S25Monitor:
    def __init__(self, target_ip):
        self.ip = target_ip
        self.port = None
        self.connected = False
        self.failover_queue = queue.Queue(maxsize=1000)

    @property
    def target(self):
        return f"{self.ip}:{self.port}" if self.port else None

    def connect(self):
        self.connected = False
        self.port = discover_s25_wireless_port()
        
        if not self.port:
            logger.error(f"[-] S25 Edge ({self.ip}) is offline or Wireless Debugging is disabled.")
            return False

        logger.info(f"[*] Initializing connection handshake to {self.target}...")
        try:
            subprocess.run([ADB_PATH, "disconnect", self.target], stdout=subprocess.DEVNULL, timeout=2)
            res = subprocess.run(
                [ADB_PATH, "connect", self.target],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=5
            )
            if "connected" in res.stdout:
                logger.info(f"[+] Secure bridge successfully stabilized on {self.target}!")
                self.connected = True
                return True
            else:
                logger.error(f"[-] Handshake refused: {res.stdout.strip()}")
        except Exception as e:
            logger.error(f"[-] Bridge instantiation crashed: {e}")
        return False

    def run_adb_shell(self, cmd_args):
        if not self.connected or not self.target:
            return None
        full_cmd = [ADB_PATH, "-s", self.target, "shell"] + cmd_args
        try:
            proc = subprocess.run(full_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
            if proc.returncode == 0:
                return proc.stdout
        except Exception:
            self.connected = False
        return None

    def parse_battery(self):
        raw = self.run_adb_shell(["dumpsys", "battery"])
        if not raw:
            return None
        metrics = {}
        level = re.search(r"level:\s+(\d+)", raw)
        temp = re.search(r"temperature:\s+(\d+)", raw)
        voltage = re.search(r"voltage:\s+(\d+)", raw)
        
        if level:
            metrics["level"] = int(level.group(1))
        if temp:
            metrics["temperature"] = float(temp.group(1)) / 10.0
        if voltage:
            metrics["voltage"] = float(voltage.group(1)) / 1000.0
        return metrics

    def parse_cpu(self):
        raw = self.run_adb_shell(["dumpsys", "cpuinfo"])
        if not raw:
            return None
        total_match = re.search(r"(\d+(?:\.\d+)?)%\s+TOTAL:", raw)
        if total_match:
            return {"total_load": float(total_match.group(1))}
        return {"total_load": 0.0}

# ====================================================================
# MASTER DAEMON PIPELINE
# ====================================================================
def run_telemetry_service():
    lock = SingleInstanceLock(LOCK_FILE)
    lock.acquire()
    
    logger.info("Initializing Hardened Watchtower Telemetry Loop...")
    monitor = S25Monitor(S25_EDGE_IP)
    
    try:
        influx_client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
        write_pipeline = influx_client.write_api(write_options=SYNCHRONOUS)
    except Exception as e:
        logger.critical(f"[-] Failed to bind InfluxDB endpoint: {e}")
        lock.release()
        sys.exit(1)

    try:
        while True:
            if not monitor.connected:
                if not monitor.connect():
                    time.sleep(POLL_INTERVAL)
                    continue
                # Restore display wakefulness on successful pairing
                monitor.run_adb_shell(["input", "keyevent", "224"])

            battery_metrics = monitor.parse_battery()
            cpu_metrics = monitor.parse_cpu()
            
            points = []
            now_ns = time.time_ns()
            
            if battery_metrics:
                pt_batt = Point("s25_battery") \
                    .tag("node", S25_NODE_TAG) \
                    .field("level", battery_metrics["level"]) \
                    .field("temperature", battery_metrics["temperature"]) \
                    .field("voltage", battery_metrics["voltage"]) \
                    .field("active_port", float(monitor.port)) \
                    .time(now_ns, WritePrecision.NS)
                points.append(pt_batt)
                
            if cpu_metrics:
                pt_cpu = Point("s25_cpu") \
                    .tag("node", S25_NODE_TAG) \
                    .field("total_load", cpu_metrics["total_load"]) \
                    .time(now_ns, WritePrecision.NS)
                points.append(pt_cpu)
                
            if points:
                try:
                    # Flush memory queue first if populated
                    while not monitor.failover_queue.empty():
                        stale_pt = monitor.failover_queue.get_nowait()
                        write_pipeline.write(bucket=INFLUX_BUCKET, record=stale_pt)
                    
                    write_pipeline.write(bucket=INFLUX_BUCKET, record=points)
                except Exception:
                    for pt in points:
                        if not monitor.failover_queue.full():
                            monitor.failover_queue.put_nowait(pt)
                            
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        logger.info("[*] SIGINT received. Shutting down gracefully.")
    finally:
        lock.release()

if __name__ == "__main__":
    run_telemetry_service()
