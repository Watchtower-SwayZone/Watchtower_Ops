#!/usr/bin/env python3
"""
PROJECT WATCHTOWER: SMART TV SECURITY AUDIT & TELEMETRY DAEMON
Description: Connects to a target Android TV/AOSP device via ADB, 
             extracts kernel-level security configurations (ro.debuggable, ro.secure, ro.build.type),
             and streams normalized compliance metrics directly to InfluxDB.
"""

import os
import sys
import time
import socket
import subprocess
import re
import logging
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# ====================================================================
# CONFIGURATION CONSTANTS
# ====================================================================
TV_IP         = "192.168.68.115"  # Configurable TV/Streaming Box IP address
TV_PORT       = 5555              # Standard ADB Port
TV_NODE_TAG   = "android_tv_box"

INFLUX_URL    = os.getenv("INFLUX_URL", "http://host.docker.internal:8086")
INFLUX_TOKEN  = os.getenv("INFLUX_TOKEN", "your-rotated-dashboard-token")
INFLUX_ORG    = os.getenv("INFLUX_ORG", "watchtower")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "watchtower")

POLL_INTERVAL = 30  # Polling/Auditing interval in seconds
LOCK_FILE     = os.path.join(os.getenv("TEMP", "/tmp"), "tv_security_audit.lock")

# Logging System
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [TV_AUDIT_C2] [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("D:/Watchtower_Ops/C2_Activity.log", encoding="utf-8")
    ]
)
logger = logging.getLogger("tv_audit")

# ====================================================================
# PROCESS SINGLETON BOUNDARY CONTROL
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
                    logger.critical("[-] Twin instance detected. Aborting TV security audit daemon.")
                    sys.exit(1)
            else:
                import fcntl
                try:
                    fcntl.lockf(self.lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except IOError:
                    logger.critical("[-] Twin instance detected. Aborting TV security audit daemon.")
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
# TV AUDIT & TELEMETRY ENGINE
# ====================================================================
class TVSecurityAuditor:
    def __init__(self, ip, port):
        self.ip = ip
        self.port = port
        self.target = f"{ip}:{port}"
        self.connected = False

    def connect(self):
        """Attempts to establish a clean socket connection via ADB."""
        self.connected = False
        
        # Fast socket TCP handshake test to check if port 5555 is reachable
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(2.0)
                if s.connect_ex((self.ip, self.port)) != 0:
                    logger.warning(f"[-] Port {self.port} on target {self.ip} is closed or unreachable.")
                    return False
        except Exception as socket_err:
            logger.error(f"[-] Socket check failed on {self.target}: {socket_err}")
            return False

        logger.info(f"[*] Dispatching decoupled handshake: 'adb connect {self.target}'")
        try:
            # Tear down stale routing paths
            subprocess.run(["adb", "disconnect", self.target], stdout=subprocess.DEVNULL, timeout=2)
            
            res = subprocess.run(
                ["adb", "connect", self.target],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=5
            )
            
            if "connected" in res.stdout:
                logger.info(f"[+] Socket stabilized: Secure bridge initialized on {self.target}")
                self.connected = True
                return True
            else:
                logger.error(f"[-] ADB Connection refused: {res.stdout.strip()}")
        except Exception as e:
            logger.error(f"[-] Bridge instantiation crashed: {e}")
        return False

    def get_system_property(self, prop_name):
        """Runs getprop to retrieve system properties securely."""
        if not self.connected:
            return None
        cmd = ["adb", "-s", self.target, "shell", "getprop", prop_name]
        try:
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=5)
            if res.returncode == 0:
                return res.stdout.strip()
        except Exception as e:
            logger.debug(f"[-] Failed to retrieve property {prop_name}: {e}")
            self.connected = False
        return None

    def execute_audit(self):
        """Audits the AOSP security boundary properties."""
        if not self.connected:
            if not self.connect():
                return None

        # Query dynamic properties
        ro_debuggable = self.get_system_property("ro.debuggable")
        ro_secure     = self.get_system_property("ro.secure")
        ro_build_type = self.get_system_property("ro.build.type")

        # Fallback disconnection to maintain zero-persistence socket states
        subprocess.run(["adb", "disconnect", self.target], stdout=subprocess.DEVNULL, timeout=2)
        self.connected = False

        if ro_debuggable is None or ro_secure is None:
            logger.warning("[-] Security audit incomplete: Properties returned empty values.")
            return None

        # Build compliance metrics
        # 1. ro.debuggable: '1' is unsafe (app debuggable), '0' is compliant
        is_debuggable_compliant = 1 if ro_debuggable == "0" else 0
        
        # 2. ro.secure: '1' is safe (enforced kernel limits), '0' is highly unsafe (root default)
        is_secure_compliant     = 1 if ro_secure == "1" else 0
        
        # 3. ro.build.type: 'user' is safe, 'userdebug' or 'eng' is typical of uncertified root boxes
        is_build_compliant      = 1 if ro_build_type == "user" else 0

        # General compliance factor: 1 = Secure, 0 = Insecure/Compromised
        overall_compliant = 1 if (is_debuggable_compliant and is_secure_compliant and is_build_compliant) else 0

        if overall_compliant:
            logger.info("[+] Security Audit passed: All properties verified secure.")
        else:
            logger.warning("[!] Security Audit FAILED: Insecure configuration detected.")

        return {
            "ro_debuggable": ro_debuggable,
            "ro_secure": ro_secure,
            "is_debuggable_compliant": is_debuggable_compliant,
            "is_secure_compliant": is_secure_compliant,
            "is_build_compliant": is_build_compliant,
            "overall_compliant": overall_compliant
        }

# ====================================================================
# MASTER DAEMON PIPELINE
# ====================================================================
def run_service():
    lock = SingleInstanceLock(LOCK_FILE)
    lock.acquire()
    
    logger.info("Initializing Hardened Watchtower Telemetry Loop...")
    monitor = TVSecurityAuditor(TV_IP, TV_PORT)
    
    try:
        influx_client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
        write_pipeline = influx_client.write_api(write_options=SYNCHRONOUS)
        logger.info("[+] InfluxDB telemetry channel initialized successfully!")
    except Exception as e:
        logger.critical(f"[-] Failed to bind InfluxDB endpoint: {e}")
        lock.release()
        sys.exit(1)

    try:
        while True:
            audit_results = auditor.execute_audit()
            
            if audit_results:
                now_ns = time.time_ns()
                
                # Construct InfluxDB Point
                pt = Point("tv_security_compliance") \
                    .tag("node", TV_NODE_TAG) \
                    .tag("tv_ip", TV_IP) \
                    .field("ro_debuggable", float(audit_results["ro_debuggable"])) \
                    .field("ro_secure", float(audit_results["ro_secure"])) \
                    .field("is_debuggable_compliant", float(audit_results["is_debuggable_compliant"])) \
                    .field("is_secure_compliant", float(audit_results["is_secure_compliant"])) \
                    .field("is_build_compliant", float(audit_results["is_build_compliant"])) \
                    .field("overall_compliant", float(audit_results["overall_compliant"])) \
                    .time(now_ns, WritePrecision.NS)
                
                try:
                    write_pipeline.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=pt)
                    logger.info(f"[+] Synced TV security audit KPIs to InfluxDB bucket '{INFLUX_BUCKET}'")
                except Exception as write_err:
                    logger.error(f"[-] Failed to write TV security metrics to InfluxDB: {write_err}")

            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        logger.info("[*] SIGINT received. Releasing daemon structures.")
    finally:
        lock.release()
        influx_client.close()
        logger.info("[+] Compliance auditor shut down cleanly.")

if __name__ == "__main__":
    run_service()
