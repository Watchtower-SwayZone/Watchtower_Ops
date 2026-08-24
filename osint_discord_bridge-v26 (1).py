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
    """Parses out raw output lines by stripping any lingering preamble blocks."""
    # Slices away everything prior to the forced prefix if the LLM output is polluted
    match = re.search(r'(?i)verdict:\s*(.*)', verdict_text)
    if match:
        return match.group(1).strip()
    return verdict_text.strip()

def query_cognitive_verdict(nodes, model_name, api_url):
    if not model_name or not api_url:
        return f"{EMOJI_ALERT} COGNITIVE LINK OFFLINE: Local Ollama daemon unreachable or model registry empty."

    # Grounding Rules Dictionary: Maps device categories to unique security profiles
    GROUNDING_RULES = {
        "tv": "- Samsung_SmartTV_Bedroom (192.168.68.102): Risk = Local remote API exploitation, cleartext DIAL protocol leaks, and SSDP/UPnP profiling.",
        "xbox": "- Xbox_Series_S (192.168.68.104): Risk = UPnP port opening leaks on Port 3074, lateral execution pivots, and network monitoring exposure.",
        "monitor": "- Samsung_SmartMonitor (192.168.68.113): Risk = Unsecured Port 8001/8002 REST endpoints, active web browser sessions, and token exposure.",
        "guest": "- Guest_Phone: Risk = Dynamic DHCP lease drift, rogue client interception, and credentials scraping."
    }

    target_nodes = []
    for n in nodes:
        ip = n.get('IP', n.get('ip', ''))
        host = n.get('Hostname', n.get('host', ''))
        if not ip or not host:
            continue
        host_lower = host.lower()
        for key, rule in GROUNDING_RULES.items():
            if key in host_lower:
                target_nodes.append((ip, host, rule))
                break

    if not target_nodes:
        return "• Subnet clear. No dynamic edge targets identified on active segments."

    # MAP-REDUCE PROCESSING: Query the local model sequentially per entity to prevent semantic bleeding
    verdicts = []
    for ip, host, rule in target_nodes:
        time.sleep(1) # Thread Settle Pause (Prevents i5 CPU saturation crashes)
        
        # IN-CONTEXT FEW-SHOT ENCODING: Direct template-driven instruction to prevent tinydolphin:latest instruction leakage.
        # We explicitly omit negative constraints, guiding the 1.1B model purely through pattern mimicry.
        prompt = (
            "You are a strict, clinical security parser. Analyze the given node using the grounding rule.\n"
            "Follow the example formatting exactly.\n\n"
            "### EXAMPLES:\n"
            "Input IP: 192.168.1.99\n"
            "Input Host: Smart_Plug_Alpha\n"
            "Grounding Rule: - Smart_Plug_Alpha: Risk = Unencrypted local APIs and remote state hijacking.\n"
            "Verdict: Exposes unencrypted local control APIs, presenting risks of remote state hijacking and unauthorized manipulation.\n\n"
            "Input IP: 192.168.1.200\n"
            "Input Host: Backup_NAS\n"
            "Grounding Rule: - Backup_NAS: Risk = Weak default credentials and localized file enumeration.\n"
            "Verdict: Relies on weak default credentials, allowing localized file system enumeration and storage access.\n\n"
            "### REAL TASK:\n"
            f"Input IP: {ip}\n"
            f"Input Host: {host}\n"
            f"Grounding Rule: {rule}\n"
            "Verdict: "
        )
        
        payload = {
            "model": model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "num_predict": 60,       # Compact prediction window (one clean sentence only)
                "temperature": 0.1,      # Strict determinism
                "repeat_penalty": 1.3    # Prevent phrase mirroring loops
            }
        }
        
        try:
            req = urllib.request.Request(
                api_url,
                data=json.dumps(payload).encode('utf-8'),
                headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'}
            )
            with urllib.request.urlopen(req, timeout=25) as response:
                res_data = json.loads(response.read().decode('utf-8'))
                raw_verdict = res_data.get("response", "Null response.").strip()
                clean_out = clean_verdict(raw_verdict)
                # Purge any remaining bullet characters or prefixes
                clean_out = re.sub(r'^[•\-\*➪\s\d\.\)]+', '', clean_out).strip()
                if clean_out:
                    verdicts.append(f"• **{host}** (`{ip}`): {clean_out}")
        except Exception as e:
            verdicts.append(f"• **{host}** (`{ip}`): {EMOJI_BRAIN} Local inference timeout ({e}).")

    return "\n".join(verdicts)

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
    desc_primary = f"### {EMOJI_SATELLITE} SWAYZONE TOPOLOGICAL SWEEP COMPLETE\n\n"
    desc_primary += f"**{EVAL_LOCK} CORE INFRASTRUCTURE**\n"
    for n in core_infra:
        desc_primary += f"\u2022 `{n['ip']}` | **{n['host']}** ({EMOJI_GREEN_DOT} `{n['status']}`)\n"
    if not core_infra:
        desc_primary += "*No core infrastructure elements mapped.*\n"
    
    desc_primary += f"\n**{EMOJI_PHONE} MOBILE & HUD EDGE TARGETS**\n"
    for n in mobile_targets:
        desc_primary += f"\u2022 `{n['ip']}` | **{n['host']}** ({EMOJI_BLUE_DOT} `{n['status']}`)\n"
    if not mobile_targets:
        desc_primary += "*No active edge targets identified.*\n"

    desc_secondary = f"**{EMOJI_SATELLITE} UNMAPPED NETWORK LEFTOVERS**\n"
    for n in unmapped_nodes:
        desc_secondary += f"\u2022 `{n['ip']}` | **{n['host']}** ({EMOJI_WHITE_DOT} `{n['status']}`)\n"
    if not unmapped_nodes:
        desc_secondary += "*No unmapped leftovers registered.*"

    if custom_msg:
        desc_secondary += f"\n\n**System Notice:**\n{custom_msg}"

    # Incorporating a high-density, terminal-themed ANSI code block inside the description of a separate, third embed block
    # This solves the 1024-character limit on field.value!
    ansi_verdict = "```ansi\n"
    if "OFFLINE" in verdict:
        ansi_verdict += f"\u001b[1;31m[!] {verdict}\u001b[0m\n"
    else:
        ansi_verdict += f"\u001b[1;36m\u2022 COGNITIVE ANOMALY VERDICT:\u001b[0m\n"
        for line in verdict.split("\n"):
            line_str = line.strip()
            if line_str:
                if line_str.startswith("•") or line_str.startswith("-"):
                    line_str = re.sub(r'^[\•\-]+', '', line_str).strip()
                    ansi_verdict += f"\u001b[0;32m\u27aa {line_str}\u001b[0m\n"
                else:
                    ansi_verdict += f"\u001b[0;32m{line_str}\u001b[0m\n"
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
            },
            {
                "title": f"{EMOJI_BRAIN} LOCAL COGNITIVE INTELLIGENCE ANALYSIS",
                "description": ansi_verdict,
                "color": 65280,  # Matrix Green (0x00FF00)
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
