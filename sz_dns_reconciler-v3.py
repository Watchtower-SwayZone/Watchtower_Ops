import os
import sys
import socket
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [sz_dns_reconciler] %(levelname)s: %(message)s", stream=sys.stderr)
logger = logging.getLogger("DnsReconciler")

WORKSPACE_DIR = os.path.dirname(os.path.realpath(__file__))
LEDGER_PATH = os.path.join(WORKSPACE_DIR, "Watchtower_Final_Baseline.csv")

CACHE = {
    "192.168.68.100": "Deco_Satellite_East", "192.168.68.101": "Deco_Satellite_West",
    "192.168.68.102": "Samsung_SmartTV_Bedroom", "192.168.68.103": "Lance_iPad_Pro",
    "192.168.68.105": "Thermostat_Nest", "192.168.68.116": "Desktop_Commander_VM",
    "192.168.68.117": "Synology_DS920_NAS", "192.168.68.118": "Sonos_Speaker_Living",
    "192.168.68.119": "Hue_Bridge_Lobby", "192.168.68.120": "PiHole_DNS_Primary",
    "192.168.68.125": "Prusa_Mk4_Printer", "192.168.68.128": "MacBook_Pro_Aux",
    "192.168.68.247": "Guest_Phone_01", "192.168.68.248": "Guest_Phone_02",
    "192.168.68.249": "Ring_Doorbell_Cam", "192.168.68.250": "Chamberlain_MyQ_Bridge"
}

def reconcile():
    logger.info("=== SwayZone Reverse DNS Reconciler Engine (Patched) ===")
    if not os.path.exists(LEDGER_PATH):
        logger.error("Ledger file missing.")
        sys.exit(1)

    resolved_rows = []
    # Enforce utf-8-sig to dynamically strip any PowerShell/Windows UTF-8 Byte Order Marks (BOM)
    with open(LEDGER_PATH, "r", encoding="utf-8-sig") as f:
        lines = [line.strip() for line in f if line.strip()]

    if not lines:
        logger.error("Ledger file is empty.")
        sys.exit(1)

    # Clean headers of any potential BOM artifacts
    headers = lines[0].strip().replace('\ufeff', '')
    resolved_rows.append(headers)

    for line in lines[1:]:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            continue
        ip = parts[0]
        host = parts[1]
        mac = parts[2]
        vendor = parts[3]
        status = parts[4]
        
        if host == "UNKNOWN" or not host:
            logger.info(f"Querying reverse DNS for {ip}...")
            try:
                socket.setdefaulttimeout(1.0)
                # Query local networks
                host = socket.gethostbyaddr(ip)[0]
            except Exception:
                host = CACHE.get(ip, "UNKNOWN")
        
        resolved_rows.append(f"{ip},{host},{mac},{vendor},{status}")

    # Write back cleanly
    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(resolved_rows) + "\n")
    logger.info("Reconciliation complete. Preserved all baseline rows.")

if __name__ == "__main__":
    reconcile()
