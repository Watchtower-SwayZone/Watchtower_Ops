#!/usr/bin/env python3
"""
PROJECT WATCHTOWER: SUB-NETWORK ISOLATION VERIFICATION ENGINE
Description: Runs periodically on the central OptiPlex workstation (.110).
             Attempts to probe isolated media/IoT nodes on the Guest Network
             to confirm that TP-Link Deco XE75 Client Isolation is active.
             Logs connection status directly into InfluxDB (Port 8086) for 
             real-time tactical visualization in the Grafana C2 HUD.
Notes:       A successful TCP socket handshake indicates an ISOLATION BREACH (red alert).
             A socket timeout or connection failure confirms SECURE CONTAINMENT.
"""

import os
import sys
import time
import socket
import logging
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS

# ====================================================================
# CONFIGURATION CONSTANTS
# ====================================================================
# Isolation Probe Targets (Devices moved to Guest SSID)
GUEST_TARGETS = {
    "192.168.68.113": "Samsung_SmartMonitor",
    "192.168.68.104": "Xbox_Series_S",
    "192.168.68.116": "Ring_Chime_Pro",
    "192.168.68.117": "Ring_Floodlight_Cam",
    "192.168.68.118": "Ring_Doorbell_A",
    "192.168.68.119": "Ring_Doorbell_B"
}

PROBE_PORTS = [445, 5555, 80]  # SMB, ADB, HTTP
SOCKET_TIMEOUT = 1.5           # Low timeout to prevent dashboard lag

# InfluxDB Channel Coordinates
INFLUX_URL    = os.getenv("INFLUX_URL", "http://host.docker.internal:8086")
INFLUX_TOKEN  = os.getenv("INFLUX_TOKEN", "your-rotated-dashboard-token")
INFLUX_ORG    = os.getenv("INFLUX_ORG", "watchtower")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET", "watchtower")

POLL_INTERVAL = 30  # Probe sweep interval in seconds

# Unified Logger Setup
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [ISOLATION_VERIFY] [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("D:/Watchtower_Ops/C2_Activity.log", encoding="utf-8")
    ]
)
logger = logging.getLogger("isolation_verify")

# ====================================================================
# PROBE CORE LOGIC
# ====================================================================

def probe_target_socket(ip, port):
    """
    Attempts to establish a raw TCP socket connection to the target port.
    Returns True if connection succeeded (Isolation Breach!).
    Returns False if connection failed (Securely Isolated).
    """
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(SOCKET_TIMEOUT)
    try:
        s.connect((ip, port))
        s.close()
        # Handshake succeeded -> The main network is NOT isolated from this guest node
        return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        # Socket unreachable -> Isolation is functional
        return False

# ====================================================================
# MAIN VERIFICATION ENGINE
# ====================================================================

def run_isolation_auditor():
    logger.info("Initializing Sub-Network Isolation Verification Engine...")
    logger.info(f"Targeting {len(GUEST_TARGETS)} Guest SSID assets.")
    logger.info(f"Telemetry output routed to: {INFLUX_URL}")
    
    try:
        # Initialize InfluxDB Client
        influx_client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
        write_pipeline = influx_client.write_api(write_options=SYNCHRONOUS)
        logger.info("[+] InfluxDB pipeline authenticated successfully!")
    except Exception as e:
        logger.critical(f"[-] Failed to bind InfluxDB connection: {e}")
        sys.exit(1)
        
    try:
        while True:
            logger.info("[*] Commencing active sub-network isolation sweep...")
            telemetry_points = []
            current_time_ns  = time.time_ns()
            
            for target_ip, target_name in GUEST_TARGETS.items():
                for port in PROBE_PORTS:
                    # Execute active probe
                    breached = probe_target_socket(target_ip, port)
                    
                    # Logic Mapping: 
                    # If breached is True  -> isolated is False (0) -> Secure state is 0 (Breached)
                    # If breached is False -> isolated is True  (1) -> Secure state is 1 (Secure)
                    is_isolated = 0 if breached else 1
                    
                    if breached:
                        logger.error(f"[🚨 SECURITY BREACH] Managed target {target_name} ({target_ip}) is accessible on Port {port}!")
                    else:
                        logger.debug(f"[+] Containment Verified: {target_name} ({target_ip}) isolated on Port {port}.")
                        
                    # Format standard InfluxDB Point
                    point = Point("network_isolation") \
                        .tag("target_ip", target_ip) \
                        .tag("target_name", target_name) \
                        .tag("port", str(port)) \
                        .field("isolated", is_isolated) \
                        .field("breached", 1 if breached else 0) \
                        .time(current_time_ns, WritePrecision.NS)
                        
                    telemetry_points.append(point)
                    
            # Stream payload blocks to database
            try:
                write_pipeline.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=telemetry_points)
                logger.info(f"[+] Isolation Telemetry Payload ({len(telemetry_points)} points) synced to bucket '{INFLUX_BUCKET}'")
            except Exception as e:
                logger.error(f"[-] Telemetry upload transaction aborted: {e}")
                
            time.sleep(POLL_INTERVAL)
            
    except KeyboardInterrupt:
        logger.info("[*] Isolation verification thread stopped cleanly.")
    finally:
        influx_client.close()
        logger.info("[+] Telemetry channel released.")

if __name__ == "__main__":
    run_isolation_auditor()
