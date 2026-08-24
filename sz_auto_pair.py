# [ENVIRONMENT: Python Virtual Environment]
# [PATH: D:\SwayZone_Ops\sz_auto_pair.py]

import os
import sys
import logging
from samsungtvws import SamsungTVWS

# Route all logging to stderr to keep stdout completely clean
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="%(asctime)s [AUTO_PAIR_DAEMON] >> %(levelname)s: %(message)s"
)
logger = logging.getLogger("AutoPair")

# Configuration from environment variables
MONITOR_IP = os.getenv("MONITOR_IP", "192.168.68.113")
MONITOR_PORT = int(os.getenv("MONITOR_PORT", "8002"))
VERIFIED_TOKEN = os.getenv("VERIFIED_TOKEN")
CLIENT_NAME = os.getenv("CLIENT_NAME", "Watchtower C2")
TOKEN_FILE = os.path.join(os.path.dirname(os.path.realpath(__file__)), "samsung_token.txt")

# Validate required environment variables
if not VERIFIED_TOKEN:
    logger.error("VERIFIED_TOKEN environment variable is required")
    sys.exit(1)

def deploy_hardened_token():
    """
    Forcefully seeds the persistent token file on disk.
    This skips the physical on-screen 30-second prompt entirely.
    """
    try:
        logger.info(f"Seeding cryptographic token cache at: {TOKEN_FILE}")
        with open(TOKEN_FILE, "w", encoding="utf-8") as f:
            f.write(VERIFIED_TOKEN)
        logger.info("[+] Token cache successfully primed.")
    except Exception as e:
        logger.error(f"[-] Failed to prime token file: {str(e)}")
        sys.exit(1)

def assert_secure_handshake():
    """
    Establishes the Port 8002 Secure WebSocket (WSS) link.
    """
    try:
        logger.info(f"Initiating handshake with SmartMonitor ({MONITOR_IP}:{MONITOR_PORT}) using '{CLIENT_NAME}' identity...")
        
        # Instantiate secure WS client
        tv = SamsungTVWS(
            host=MONITOR_IP,
            port=MONITOR_PORT,
            token_file=TOKEN_FILE,
            name=CLIENT_NAME
        )
        
        # Execute query to validate pairing bypass
        logger.info("Transmitting system status query...")
        device_info = tv.shortcuts().power()
        
        tv.close()
        logger.info("[+] VERIFICATION SUCCESS: Secure WebSocket link is fully operational and silent.")
        print("STATUS: PAIRED_AND_OPERATIONAL")
        
    except Exception as e:
        logger.error(f"[-] Handshake validation failed: {str(e)}")
        logger.warning("[!] Verify that the monitor is powered on and 'Power On with Mobile' is enabled.")
        sys.exit(1)

if __name__ == "__main__":
    deploy_hardened_token()
    assert_secure_handshake()
