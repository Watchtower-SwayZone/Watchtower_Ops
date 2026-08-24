import os
import requests
import getpass

# Tier 1: Check environment variable
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")

# Tier 2: Secure runtime prompt if missing
if not WEBHOOK_URL:
    WEBHOOK_URL = getpass.getpass("[*] Tier 2 Runtime Prompt - Enter Discord Webhook URL: ")

if not WEBHOOK_URL:
    print("[-] Error: No Webhook URL provided.")
    exit(1)

summary = (
    "**[SWAYZONE TELEMETRY DISPATCH: SESSION SUMMARY]**\n\n"
    "- **Layer 7 Socket Resolution:** Resolved Invoke-RestMethod connection receive crash by decoupling outbound C2 client from inbound HTTP server.\n"
    "- **Tri-Node Topology Deployed:** swayzone_api_listener (FastAPI JSON-RPC on :8001), swayzone_c2_isolated (Discord Bot), swayzone_streamlit_dashboard (UI on :8501).\n"
    "- **Protocol Compliance:** Enforced strict JSON-RPC 2.0 specs, standardized error codes (-32600, -32601, -32603), and fixed FastAPI scope variables (req_id).\n"
    "- **Environment Flush:** Cleared Winsock bindings, purged Kali Linux proxy states, and updated WSL config for Mirrored Networking (hostAddressLoopback).\n"
    "- **Verification Status:** Health and execute_command route validated successfully via local loopback."
)

payload = {
    "content": summary
}

response = requests.post(WEBHOOK_URL, json=payload)

if response.status_code == 204 or response.status_code == 200:
    print("[+] Telemetry summary successfully pushed via Webhook.")
else:
    print(f"[-] Webhook push failed with status code {response.status_code}: {response.text}")