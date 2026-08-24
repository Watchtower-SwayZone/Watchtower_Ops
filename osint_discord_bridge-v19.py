import os
import sys
import json
import csv
import urllib.request
import time
import re
from datetime import datetime

# ==========================================
# SWAYZONE ACTIVE TELEMETRY CONFIGURATION
# ==========================================
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/1539627672538316870/ayODmSdGTaAzpi0cGSpxTmdCtHXNbQCJ_jfn2bIUOSg886kFufYsU9cySbqWG3keJpsQ")
WORKSPACE_DIR = os.path.dirname(os.path.realpath(__file__))
LEDGER_PATH = os.path.join(WORKSPACE_DIR, "Watchtower_Final_Baseline.csv")

# 100% ANSI/PowerShell-immune Escaped Unicode Glyphs
EMOJI_GEAR = "\u2699\ufe0f"       # ⚙️
EMOJI_SATELLITE = "\ud83d\udce1"  # 📡
EVAL_LOCK = "\ud83d\udd12"         # 🔒
EMOJI_PHONE = "\ud83d\udcf1"      # 📱
EMOJI_GREEN_DOT = "\ud83d\udfe2"  # 🟢
EMOJI_BLUE_DOT = "\ud83d\udd35"   # 🔵
EMOJI_WHITE_DOT = "\u26aa"        # ⚪
EMOJI_BRAIN = "\ud83e\udde0"      # 🧠
EMOJI_ALERT = "\u26a0\ufe0f"      # ⚠️

def load_baseline():
    if not os.path.exists(LEDGER_PATH):
        sys.stderr.write(f"[-] Ledger file missing at {LEDGER_PATH}\n")
        return []
    nodes = []
    try:
        # csv.DictReader with utf-8-sig natively handles headers and strips BOM signature
        with open(LEDGER_PATH, mode='r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Strip keys and values to protect against spacing artifacts and BOM corruption
                clean_row = {k.strip(): v.strip() for k, v in row.items() if k is not None and v is not None}
                if clean_row.get('IP'):
                    nodes.append(clean_row)
    except Exception as e:
        sys.stderr.write(f"[-] Failed to read baseline ledger: {e}\n")
    return nodes

def get_active_ollama_model():
    """Queries local Ollama API tags to determine model, enforcing a graceful fallback."""
    endpoints = ["http://ollama:11434/api/tags", "http://127.0.0.1:11434/api/tags"]
    for url in endpoints:
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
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

def clean_verdict(verdict_text):
    """Dynamic output deframer that strips sycophantic assistant preambles and structural noise."""
    prefixes_to_strip = [
        "certainly, i can analyze the active subnet nodes from the swayzone baseline ledger and provide a clinical, 2-sentence technical security verdict.",
        "certainly, i can analyze the active subnet nodes from the swayzone baseline ledger and provide a clinical, 2-sentence technical security verdict",
        "certainly, here is the clinical, 2-sentence technical security verdict:",
        "certainly, here is the clinical, 2-sentence technical security verdict",
        "based on the provided baseline ledger, here is a clinical, 2-sentence technical security verdict:",
        "based on the provided baseline ledger, here is a clinical, 2-sentence technical security verdict",
        "based on the swayzone baseline ledger, here is a clinical, 2-sentence technical security verdict:",
        "based on the swayzone baseline ledger, here is a clinical, 2-sentence technical security verdict",
        "certainly, here are the high-risk lateral exposure paths identified:",
        "certainly, here are the high-risk lateral exposure paths identified",
        "here are the high-risk lateral exposure paths identified:",
        "here are the high-risk lateral exposure paths identified",
        "certainly, i can help you with that.",
        "certainly, i can help with that.",
        "certainly, here is the analysis:",
        "certainly, here is the analysis",
        "certainly, here is a clinical,",
        "certainly, here is",
        "certainly,"
    ]
    
    verdict_lower = verdict_text.lower()
    for prefix in prefixes_to_strip:
        if verdict_lower.startswith(prefix):
            verdict_text = verdict_text[len(prefix):].strip()
            verdict_lower = verdict_text.lower()
            
    # Strip any leading punctuation like colons, dashes, or newlines
    verdict_text = re.sub(r'^[:\-\s\n\•\➪\➔]+', '', verdict_text).strip()
    return verdict_text

def query_cognitive_verdict(nodes, model_name, api_url):
    if not model_name or not api_url:
        return f"{EMOJI_ALERT} COGNITIVE LINK OFFLINE: Local Ollama daemon unreachable or model registry empty."

    # MAP-REDUCE PATTERN: Condense the 21-node ledger to prevent Context Saturation inside the 1.1B model.
    # Filter out static core assets and focus exclusively on high-risk dynamic edge leases.
    filtered_nodes = []
    for n in nodes:
        ip = n.get('IP', '')
        host = n.get('Hostname', '')
        if any(term in host.lower() for term in ["tv", "monitor", "xbox", "guest", "unknown"]):
            filtered_nodes.append({"IP": ip, "Host": host})
            
    payload_data = filtered_nodes if filtered_nodes else [{"Total_Nodes": len(nodes)}]

    # Dense system prompt optimized to force strict technical outputs and avoid narrative fluff.
    # We end with a prefix anchor "Verdict:\n" to guide small models into an immediate, non-conversational start.
    prompt = (
        f"Analyze these active subnet nodes from the SwayZone baseline ledger: {json.dumps(payload_data)}.\n"
        "Identify high-risk lateral exposure paths (such as unsecured SmartTVs, SmartMonitors, or unknown dynamic leases) "
        "and provide a clinical, 2-sentence technical security verdict.\n"
        "Constraint: Do not include introductory filler, salutations, or conversational sign-offs. Start directly with the node analysis.\n\n"
        "Verdict:\n"
    )
    
    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_predict": 150,      # Dynamic increase to 150 to guarantee sentence completion under i5 CPU pressure
            "temperature": 0.1       # Low temperature for deterministic, clinical reasoning
        }
    }
    
    # HARDENED RETRY & SETTLE PROTOCOL: Introduce a brief 2-second sleep to let Nmap thread storms clear,
    # and extend the socket generation timeout budget to 25 seconds for the i5-7500T CPU.
    time.sleep(2)
    try:
        req = urllib.request.Request(
            api_url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'}
        )
        with urllib.request.urlopen(req, timeout=25) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            verdict_raw = res_data.get("response", "Null verdict returned from local engine.").strip()
            return clean_verdict(verdict_raw)
    except Exception as e:
        return f"{EMOJI_ALERT} COGNITIVE LINK OFFLINE: Handshake with {api_url} failed ({e})."

def send_to_discord(custom_msg=None):
    nodes = load_baseline()
    if not nodes:
        sys.stderr.write("[-] Baseline ledger is empty or missing. Aborting Discord dispatch.\n")
        return

    # Segment nodes based on hardware criteria
    core_infra, mobile_targets, unmapped_nodes = [], [], []
    for node in nodes:
        ip = node.get('IP', node.get('ip', ''))
        host = node.get('Hostname', node.get('name', ''))
        status = node.get('Status', node.get('status', 'Clear'))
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

    # --------------------------------======================
    # DECORATION & LAYOUT COMPILATION (Unicode-Safe Pipelines)
    # --------------------------------======================
    
    # Embed 1: Top-Level Mesh Overview & Core Nodes
    desc_primary = f"### {EMOJI_SATELLITE} SWAYZONE TOPOLOGICAL SWEEP COMPLETE\\n\\n"
    desc_primary += f"**{EVAL_LOCK} CORE INFRASTRUCTURE**\\n"
    for n in core_infra:
        desc_primary += f"\\u2022 `{n['ip']}` | **{n['host']}** ({EMOJI_GREEN_DOT} `{n['status']}`)\\n"
    if not core_infra:
        desc_primary += "*No core infrastructure elements mapped.*\\n"
    
    desc_primary += f"\\n**{EMOJI_PHONE} MOBILE & HUD EDGE TARGETS**\\n"
    for n in mobile_targets:
        desc_primary += f"\\u2022 `{n['ip']}` | **{n['host']}** ({EMOJI_BLUE_DOT} `{n['status']}`)\\n"
    if not mobile_targets:
        desc_primary += "*No active edge targets identified.*\\n"

    # Embed 2: Leftover Peripheral Pool
    desc_secondary = f"**{EMOJI_SATELLITE} UNMAPPED NETWORK LEFTOVERS**\\n"
    for n in unmapped_nodes:
        desc_secondary += f"\\u2022 `{n['ip']}` | **{n['host']}** ({EMOJI_WHITE_DOT} `{n['status']}`)\\n"
    if not unmapped_nodes:
        desc_secondary += "*No unmapped leftovers registered.*"

    if custom_msg:
        desc_secondary += f"\\n\\n**System Notice:**\\n{custom_msg}"

    # Incorporating a high-density, terminal-themed ANSI code block inside the verdict field
    ansi_verdict = "```ansi\\n"
    if "OFFLINE" in verdict:
        ansi_verdict += f"\\u001b[1;31m[!] {verdict}\\u001b[0m\\n"
    else:
        ansi_verdict += f"\\u001b[1;36m\\u2022 COGNITIVE VERDICT:\\u001b[0m\\n"
        for line in verdict.split(". "):
            if line:
                ansi_verdict += f"\\u001b[0;32m\\u27aa {line.strip()}.\\u001b[0m\\n"
    ansi_verdict += "```"

    payload = {
        "username": "SwayZone Command Center",
        "avatar_url": "https://raw.githubusercontent.com/wonderwhy-er/DesktopCommanderMCP/main/icon.png",
        "embeds": [
            {
                "title": f"{EMOJI_GEAR} Project SwayZone: Active Topology",
                "description": desc_primary,
                "color": 195416,  # Rich Teal
                "timestamp": datetime.utcnow().isoformat() + "Z"
            },
            {
                "title": f"{EMOJI_SATELLITE} Network Node Expansion Map",
                "description": desc_secondary,
                "color": 3447003, # Cyber Blue
                "fields": [
                    {
                        "name": f"{EMOJI_BRAIN} LOCAL COGNITIVE INTELLIGENCE ANALYSIS",
                        "value": ansi_verdict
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

def dispatch_telemetry(csv_path=None, custom_msg=None):
    """Bridges backward compatibility with legacy mesh_sync_skill.py trigger paths."""
    global LEDGER_PATH
    if csv_path:
        LEDGER_PATH = csv_path
    send_to_discord(custom_msg=custom_msg)

if __name__ == "__main__":
    send_to_discord()
