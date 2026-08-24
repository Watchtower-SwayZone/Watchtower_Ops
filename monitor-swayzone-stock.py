import os
import sys
import time
import json
import asyncio
import urllib.request
import urllib.error

# Target SKUs for procurement (e.g. RTX 5090 Founders Edition, Ryzen 9 9950X3D)
# These represent the exact high-fidelity simulation and machine learning hardware targets
TARGET_SKUS = {
    "12663875": "NVIDIA GeForce RTX 5090 Founders Edition",
    "12663880": "ASUS TUF Gaming GeForce RTX 5090",
    "6573999": "AMD Ryzen 9 9950X3D 16-Core Processor"
}

POLL_INTERVAL = 30  # Polling interval in seconds
STATE_FILE = "swayzone_stock_state.json"

def get_secure_webhook():
    """Retrieve the Discord Webhook URL securely from the environment block."""
    webhook_url = os.environ.get('SWAYZONE_WEBHOOK_URL')
    if not webhook_url:
        print("[FAIL] Secure environment variable 'SWAYZONE_WEBHOOK_URL' is not defined.")
        print("[ACTION] Please define your Discord webhook URL at the system or process scope.")
        sys.exit(1)
    return webhook_url

def get_bestbuy_api_key():
    """Retrieve the Best Buy Developer API key securely from environment."""
    api_key = os.environ.get('BESTBUY_API_KEY')
    if not api_key:
        print("[WARNING] 'BESTBUY_API_KEY' is not set. Operating in DEMO Mode with simulated inventory checks.")
        return "DEMO_KEY"
    return api_key

def load_previous_state():
    """Load the previous availability state to prevent spamming notifications on every poll."""
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def save_current_state(state):
    """Save the active availability state of target SKUs to disk."""
    try:
        with open(STATE_FILE, 'w') as f:
            json.dump(state, f, indent=4)
    except Exception as e:
        print(f"[ERROR] Failed to save local state cache: {e}")

def dispatch_startup_card(webhook_url, api_key):
    """Dispatches a dedicated startup handshake embed to verify the Discord bridge status."""
    mode_text = "🔒 SECURE PRODUCTION" if api_key != "DEMO_KEY" else "🧪 SIMULATED DEMO MODE"
    payload = {
        "embeds": [
            {
                "title": "SwayZone Procurement Daemon Initialized",
                "description": "The background stock polling daemon has successfully handshaked with the active terminal session.",
                "color": 3447003, # Cyber Cyan
                "fields": [
                    {"name": "Status", "value": "🟢 ACTIVE", "inline": True},
                    {"name": "Mode", "value": f"`{mode_text}`", "inline": True},
                    {"name": "Target Count", "value": f"`{len(TARGET_SKUS)} SKUs`", "inline": True},
                    {"name": "Trigger Delay", "value": f"`{POLL_INTERVAL}s frequency`", "inline": True}
                ],
                "footer": {
                    "text": "SwayZone Headless Procurement Daemon"
                },
                "timestamp": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            }
        ]
    }
    try:
        req = urllib.request.Request(
            webhook_url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'}
        )
        with urllib.request.urlopen(req) as response:
            if response.status == 204 or response.status == 200:
                print("[SUCCESS] Dispatched startup handshake embed to Discord.")
    except Exception as e:
        print(f"[FAIL] Startup handshake with Discord REST gateway failed: {e}")

def dispatch_discord_notification(webhook_url, sku, name, price, online_avail, instore_avail):
    """Sends a rich, styled Discord embed directly to your mobile app when stock status flips."""
    status_text = "🟢 IN STOCK" if (online_avail or instore_avail) else "🔴 OUT OF STOCK"
    embed_color = 3066993 if (online_avail or instore_avail) else 15158332  # Green vs Red

    payload = {
        "embeds": [
            {
                "title": f"SwayZone Stock Alert: {name}",
                "description": f"An active stock status change has been detected on the Best Buy catalog interface.",
                "color": embed_color,
                "fields": [
                    {"name": "Target SKU", "value": f"`{sku}`", "inline": True},
                    {"name": "MSRP Value", "value": f"${price:.2f}" if price else "Pricing Pending", "inline": True},
                    {"name": "Availability State", "value": f"**{status_text}**", "inline": False},
                    {"name": "Online Shipping", "value": "Available" if online_avail else "Unavailable", "inline": True},
                    {"name": "In-Store Pickup", "value": "Available" if instore_avail else "Unavailable", "inline": True}
                ],
                "footer": {
                    "text": "SwayZone Headless Procurement Daemon"
                },
                "timestamp": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            }
        ]
    }

    try:
        req = urllib.request.Request(
            webhook_url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'}
        )
        with urllib.request.urlopen(req) as response:
            if response.status == 204 or response.status == 200:
                print(f"[SUCCESS] Dispatched stock status notification for {name} to Discord.")
    except Exception as e:
        print(f"[FAIL] Handshake failure with Discord REST gateway: {e}")

async def query_bestbuy_api(sku, api_key):
    """Executes a non-blocking network GET request to the Best Buy Products API."""
    if api_key == "DEMO_KEY":
        # Simulation model for offline testing
        await asyncio.sleep(0.5)
        return {
            "onlineAvailability": False,
            "inStoreAvailability": False,
            "salePrice": 1999.99 if "5090" in TARGET_SKUS[sku] else 999.99
        }

    url = f"https://api.bestbuy.com/v1/products/{sku}.json?show=onlineAvailability,inStoreAvailability,salePrice&apiKey={api_key}"
    
    # Run synchronous HTTP request inside the default thread executor to avoid blocking the asyncio thread
    loop = asyncio.get_event_loop()
    def fetch():
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as response:
                return json.loads(response.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code == 403:
                print(f"[FAIL] 403 Forbidden. Ensure your BESTBUY_API_KEY is correct.")
            elif e.code == 429:
                print(f"[FAIL] 429 Rate limited. Best Buy API is throttling requests.")
            raise e
        except Exception as e:
            print(f"[ERROR] Connection failed on SKU {sku}: {e}")
            raise e

    try:
        return await loop.run_in_executor(None, fetch)
    except Exception:
        return None

async def main():
    print("[SYSTEM] Starting SwayZone Headless Procurement Poller...")
    webhook_url = get_secure_webhook()
    api_key = get_bestbuy_api_key()
    
    # Send a handshake card to verify the Discord bridge status instantly on start
    dispatch_startup_card(webhook_url, api_key)
    
    previous_state = load_previous_state()
    current_state = {}

    # Initialize current state to match historical tracking
    for sku in TARGET_SKUS:
        current_state[sku] = previous_state.get(sku, False)

    print(f"[INFO] Monitoring {len(TARGET_SKUS)} target SKUs on {POLL_INTERVAL}s frequency loop.")
    
    try:
        while True:
            for sku, name in TARGET_SKUS.items():
                print(f"[POLL] Fetching inventory telemetry for: {name} (SKU: {sku})...")
                data = await query_bestbuy_api(sku, api_key)
                
                if data:
                    online_avail = data.get("onlineAvailability", False)
                    instore_avail = data.get("inStoreAvailability", False)
                    price = data.get("salePrice", 0.0)
                    is_available = online_avail or instore_avail
                    
                    last_known_availability = current_state.get(sku, False)
                    
                    # Core Trigger Logic: Only dispatch Discord POST if availability shifts!
                    if is_available != last_known_availability:
                        print(f"[STATE CHANGE] {name} flipped from {'In Stock' if last_known_availability else 'Out of Stock'} to {'In Stock' if is_available else 'Out of Stock'}.")
                        dispatch_discord_notification(webhook_url, sku, name, price, online_avail, instore_avail)
                        current_state[sku] = is_available
                        save_current_state(current_state)
                    else:
                        print(f"[STABLE] {name} remains {'In Stock' if is_available else 'Out of Stock'}. Bypassing dispatch to protect rate limit.")
                else:
                    print(f"[WARNING] API did not return data for {sku}. Skipping this poll loop.")
                
                # Dynamic delay between individual SKU queries to bypass immediate API rate-limit walls
                await asyncio.sleep(2)
                
            await asyncio.sleep(POLL_INTERVAL)
    except asyncio.CancelledError:
        print("\n[SYSTEM] Poller shutdown signal received.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[SYSTEM] Process terminated by Operator.")