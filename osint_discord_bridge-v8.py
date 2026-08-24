import os
import sys
import json
import urllib.request
from datetime import datetime

WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/1539627672538316870/ayODmSdGTaAzpi0cGSpxTmdCtHXNbQCJ_jfn2bIUOSg886kFufYsU9cySbqWG3keJpsQ")
WORKSPACE_DIR = os.path.dirname(os.path.realpath(__file__))
# Note: Keeping the physical ledger filename as is to maintain structural compatibility with baseline directories
LEDGER_PATH = os.path.join(WORKSPACE_DIR, "Watchtower_Final_Baseline.csv")

def load_baseline():
    if not os.path.exists(LEDGER_PATH):
        sys.stderr.write(f"[-] Ledger file missing at {LEDGER_PATH}\n")
        return []
    nodes = []
    try:
        with open(LEDGER_PATH, mode='r', encoding='utf-8-sig') as f:
            lines = [line.strip() for line in f if line.strip()]
        if not lines:
            return []
        
        headers = [h.strip() for h in lines[0].split(',')]
        for line in lines[1:]:
            parts = [p.strip() for p in line.split(',')]
            if len(parts) == len(headers):
                row = dict(zip(headers, parts))
                if row.get('IP'):
                    nodes.append(row)
    except Exception as e:
        sys.stderr.write(f"[-] Failed to read baseline ledger: {e}\n")
    return nodes

def get_active_ollama_model():
    """Queries local Ollama API tags to determine model, enforcing a graceful fallback."""
    endpoints = ["http://ollama:11434/api/tags", "http://127.0.0.1:11434/api/tags"]
    for url in endpoints:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            # We use a 3-second timeout for tags checking to account for initial container networking delays
            with urllib.request.urlopen(req, timeout=3) as response:
                data = json.loads(response.read().decode('utf-8'))
                models = [m.get("name") for m in data.get("models", [])]
                if "dolphin-llama3:latest" in models:
                    return "dolphin-llama3:latest", url.replace("/api/tags", "/api/generate")
                elif "tinydolphin:latest" in models:
                    return "tinydolphin:latest", url.replace("/api/tags", "/api/generate")
                elif models:
                    return models[0], url.replace("/api/tags", "/api/generate")
        except Exception:
            continue
    return None, None

def query_cognitive_verdict(nodes, model_name, api_url):
    if not model_name or not api_url:
        return "\\u26a0\\ufe0f COGNITIVE LINK OFFLINE: No active local models found in the Ollama registry. Standby for model pull."

    prompt = (
        f"Analyze these active subnet nodes from the SwayZone Command Center baseline ledger: {json.dumps(nodes)}. "
        "Identify high-risk elements (such as SmartTVs, SmartMonitors, or unknown leases) and provide a concise, "
        "2-3 sentence technical security verdict. Do not use filler or pleasantries."
    )
    
    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_predict": 120,
            "temperature": 0.1
        }
    }
    
    try:
        req = urllib.request.Request(
            api_url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'}
        )
        # Enforce a slightly longer timeout (8 seconds) to allow cold-boot weight loading of local models
        with urllib.request.urlopen(req, timeout=8) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            return res_data.get("response", "Null verdict returned from local-first engine.").strip()
    except Exception as e:
        return f"\\u26a0\\ufe0f COGNITIVE LINK OFFLINE: Handshake with {api_url} failed ({e})."

def send_to_discord():
    nodes = load_baseline()
    if not nodes:
        sys.stderr.write("[-] Baseline registry is empty or missing. Aborting Discord dispatch.\n")
        return

    # Categorize nodes based on schema
    core_infra, mobile_targets, unmapped_nodes = [], [], []
    for node in nodes:
        ip, host, status = node.get('IP', ''), node.get('Hostname', ''), node.get('Status', 'Clear')
        info = {"ip": ip, "host": host, "status": status}
        if "Gateway" in host or "host.docker" in host or ip in ["192.168.68.1", "192.168.68.107"]:
            core_infra.append(info)
        elif any(t in host for t in ["Edge", "Monitor", "Xbox", "TV"]):
            mobile_targets.append(info)
        else:
            unmapped_nodes.append(info)

    # Handshake with Ollama
    model_name, api_url = get_active_ollama_model()
    verdict = query_cognitive_verdict(nodes, model_name, api_url)
    
    # Clean unicode escape sequences mapped to strings for platform independence
    emoji_gear = "\u2699\ufe0f"
    emoji_sat = "\ud83d\udef0\ufe0f"
    emoji_lock = "\ud83d\udd12"
    emoji_bullet = "\u2022"
    emoji_green = "\ud83d\udfe2"
    emoji_phone = "\ud83d\udcf1"
    emoji_blue = "\ud83d\udd35"
    emoji_dish = "\ud83d\udce1"
    emoji_white = "\u26aa"
    emoji_warn = "\u26a0\ufe0f"

    # Embed 1: Core System & Primary Edge targets (Strict naming system enforcement: "SwayZone", NOT "Watchtower")
    desc_primary = f"### {emoji_sat} SWAYZONE TOPOLOGICAL SWEEP COMPLETE\n\n"
    desc_primary += f"**{emoji_lock} CORE INFRASTRUCTURE**\n"
    for n in core_infra:
        desc_primary += f"{emoji_bullet} `{n['ip']}` | **{n['host']}** ({emoji_green} `{n['status']}`)\n"
    if not core_infra:
        desc_primary += f"*{emoji_bullet} No core infrastructure elements mapped.*\n"
    
    desc_primary += f"\n**{emoji_phone} MOBILE & HUD EDGE TARGETS**\n"
    for n in mobile_targets:
        desc_primary += f"{emoji_bullet} `{n['ip']}` | **{n['host']}** ({emoji_blue} `{n['status']}`)\n"
    if not mobile_targets:
        desc_primary += f"*{emoji_bullet} No edge targets active.*\n"

    # Embed 2: Expanded Unmapped Network leftovers
    desc_secondary = f"**{emoji_dish} UNMAPPED NETWORK LEFTOVERS**\n"
    for n in unmapped_nodes:
        desc_secondary += f"{emoji_bullet} `{n['ip']}` | **{n['host']}** ({emoji_white} `{n['status']}`)\n"
    if not unmapped_nodes:
        desc_secondary += f"*{emoji_bullet} No unmapped leftovers.*"

    payload = {
        "username": "SwayZone Command Center",
        "avatar_url": "https://raw.githubusercontent.com/wonderwhy-er/DesktopCommanderMCP/main/icon.png",
        "embeds": [
            {
                "title": f"{emoji_gear} Project SwayZone: Active Topology",
                "description": desc_primary,
                "color": 195416,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            },
            {
                "title": f"{emoji_dish} Network Node Expansion Map",
                "description": desc_secondary,
                "color": 3447003,
                "fields": [
                    {
                        "name": "\ud83e\udde0 LOCAL COGNITIVE INTELLIGENCE ANALYSIS",
                        "value": f"```\n{verdict}\n```"
                    }
                ],
                "footer": {
                    "text": f"Total Mapped Nodes: {len(nodes)} | Active Model: {model_name or 'None'} | Sovereign Control State",
                    "icon_url": "https://cdn.jsdelivr.net/npm/simple-icons@v7/icons/knowledgebase.svg"
                }
            }
        ]
    }

    req = urllib.request.Request(
        WEBHOOK_URL,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'}
    )
    try:
        with urllib.request.urlopen(req) as response:
            sys.stdout.write("[+] SwayZone alert cleanly dispatched to Discord.\n")
    except Exception as e:
        sys.stderr.write(f"[-] Failed to dispatch Discord Webhook: {e}\n")

if __name__ == "__main__":
    send_to_discord()
