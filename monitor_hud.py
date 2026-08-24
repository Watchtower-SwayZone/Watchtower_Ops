import os
import logging
import wakeonlan
from samsungtvws import SamsungTVWS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [MONITOR_HUD] >> %(message)s"
)
logger = logging.getLogger("SmartMonitor")

# Hardware Targeting
MONITOR_IP = "192.168.68.113"
MONITOR_MAC = "F2:2C:30:30:63:60"
C2_DASHBOARD_URL = "https://watchtower-swayzone.github.io/"
TOKEN_FILE = os.path.join(os.path.dirname(os.path.realpath(__file__)), "samsung_token.txt")

def deploy_hud():
    logger.info(f"Waking MAC {MONITOR_MAC} via wake()...")
    wakeonlan.wake(MONITOR_MAC)
    
    logger.info(f"Targeting {MONITOR_IP}. Attempting adaptive port connection...")
    
    # 1st Vector: Port 8002 (Encrypted / Token Required)
    try:
        logger.info("Probing Port 8002 (Encrypted)...")
        tv = SamsungTVWS(host=MONITOR_IP, port=8002, token_file=TOKEN_FILE)
        tv.open_browser(C2_DASHBOARD_URL) # This triggers the actual connection
        logger.info("SUCCESS: Connected on Port 8002. HUD deployed.")
        return
    except Exception as e:
        logger.warning(f"Port 8002 refused: {e}")

    # 2nd Vector: Port 8001 (Unencrypted Legacy)
    try:
        logger.info("Probing Port 8001 (Unencrypted)...")
        tv = SamsungTVWS(host=MONITOR_IP, port=8001)
        tv.open_browser(C2_DASHBOARD_URL)
        logger.info("SUCCESS: Connected on Port 8001. HUD deployed.")
    except Exception as e:
        logger.error(f"Port 8001 refused: {e}")
        logger.error("FATAL: Ensure monitor is physically ON, IP is exactly 192.168.68.113, and OptiPlex is not in the TV's Denied list.")

if __name__ == "__main__":
    deploy_hud()