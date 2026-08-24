import os
import sys
import json
import urllib.request
import socket
from datetime import datetime

# Secure configuration boundaries
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "https://discord.com/api/webhooks/1539627672538316870/ayODmSdGTaAzpi0cGSpxTmdCtHXNbQCJ_jfn2bIUOSg886kFufYsU9cySbqWG3keJpsQ")
WORKSPACE_DIR = os.path.dirname(os.path.realpath(__file__))
LEDGER_PATH = os.path.join(WORKSPACE_DIR, "Watchtower_Final_Baseline.csv")

# Dynamic Ollama Endpoint Selection based on Environment Variables
DOCKER_ENV = os.environ.get("DOCKER_ENV", "false")
if DOCKER_ENV == "true":
    OLLAMA_API_URL = "http://ollama:11434/api/generate"
else:
    OLLAMA_API_URL = "http://127.0.0.1:11434/api/generate"

OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "dolphin-llama3:latest")

def load_baseline():
    if not os.path.exists(LEDGER_PATH):
        sys.stderr.write(f"[-] Ledger missing at: {LEDGER_PATH}\n")
        return []
    nodes = []
    try:
        # Utilize 'utf-8-sig' to elegantly strip any Windows PowerShell Byte Order Marks (BOM)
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
        sys.stderr.write(f"[-] Critical exception during ledger parse: {e}\n")
    return nodes

def query_cognitive_verdict(nodes):
    """
    Interfaces with the local Ollama instance to analyze the parsed network topology 
    for security anomalies, unauthorized leases, or suspicious hosts.
    """
    if not nodes:
        return "No telemetry nodes detected for cognitive analysis."
    
    # Construct a highly dense, unstructured text payload representing the active mesh
    topology_summary = ", ".join([f"{n.get('IP')} ({n.get('Hostname')})" for n in nodes])
    
    prompt = (
        f"You are the SwayZone Red-Team Exocortex. Analyze this active local network topology baseline "
        f"for potential rogue nodes, structural anomalies, or lateral entry vectors: {topology_summary}.\n\n"
        f"CRITICAL CONSTRAINT:\n"
        f"1. Output your analysis as a highly dense, clinical verdict strictly under 90 words.\n"
        f"2. Focus only on the most impressive structural risk (e.g. unknown satellites, unmapped leases, or IoT arrays).\n"
        f"3. Do NOT include preambles, friendly filler, or sign-offs. Start immediately with '💀 COGNITIVE ANOMALY VERDICT:'."
    )
    
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_predict": 150,  # Prevent event-loop starvation via strict output token caps
            "temperature": 0.2
        }
    }
    
    req = urllib.request.Request(
        OLLAMA_API_URL,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    
    try:
        # Enforce strict socket timeouts to prevent synchronous main-thread locking
        with urllib.request.urlopen(req, timeout=4.0) as response:
            res_data = json.loads(response.read().decode('utf-8'))
            return res_data.get("response", "Cognitive Engine failed to generate analysis metrics.").strip()
    except Exception as e:
        # Graceful failover to circuit-breaker state if local Ollama daemon is offline or timed out
        return f"⚠️ COGNITIVE LINK OFFLINE: Local Ollama daemon unreachable on {OLLAMA_API_URL} ({e})."

def send_to_discord():
    nodes = load_baseline()
    if not nodes:
        sys.stderr.write("[-] Baseline registry is empty. Aborting Discord dispatch.\n")
        return

    # Request the AI evaluation from local Ollama asynchronously before packing the Discord payload
    sys.stdout.write("[*] Initiating secure local handshake with Ollama Cognitive Engine...\n")
    cognitive_verdict = query_cognitive_verdict(nodes)
    sys.stdout.write(f"[+] Verdict generated successfully.\n")

    core_infra = []
    mobile_targets = []
    unmapped_nodes = []
    
    for node in nodes:
        ip = node.get('IP', '').strip().replace(' ', '')
        host = node.get('Hostname', '').strip()
        status = node.get('Status', 'Clear').strip()
        
        node_info = {"ip": ip, "host": host, "status": status}
        
        # Segment nodes by operational class
        if "Gateway" in host or "host.docker" in host or ip in ["192.168.68.1", "192.168.68.107"]:
            core_infra.append(node_info)
        elif any(t in host for t in ["Edge", "Monitor", "Xbox", "TV"]):
            mobile_targets.append(node_info)
        else:
            unmapped_nodes.append(node_info)

    # Embed 1: Core System & Primary Edge targets
    desc_primary = "### \ud83d\udef0\ufe0f SWAYZONE TOPOLOGICAL SWEEP COMPLETE\n"
    desc_primary += f"**Active Subnet Segment:** `192.168.68.0/24`\n"
    desc_primary += f"**Personal Intelligence:** `SwayZone Cognitive Engine Activated`\n\n"
    
    desc_primary += "**\ud83d\udd12 CORE INFRASTRUCTURE**\n"
    for node in core_infra:
        desc_primary += f"\u2022 `{node['ip']}` | **{node['host']}** (\ud83d\udfe2 `{node['status']}`)\n"
        
    desc_primary += "\n**\ud83d\udcf1 MOBILE & HUD EDGE TARGETS**\n"
    for node in mobile_targets:
        desc_primary += f"\u2022 `{node['ip']}` | **{node['host']}** (\ud83d\udd35 `{node['status']}`)\n"
    
    # Embed 2: Expanded Unmapped Network leftovers + Ollama Cognitive Verdict
    desc_secondary = "**\ud83d\udce1 UNMAPPED NETWORK LEFTOVERS**\n"
    for node in unmapped_nodes:
        desc_secondary += f"\u2022 `{node['ip']}` | **{node['host']}** (\u26aa `{node['status']}`)\n"
        
    desc_secondary += f"\n**🧠 LOCAL COGNITIVE INTELLIGENCE ANALYSIS**\n"
    desc_secondary += f"```markdown\n{cognitive_verdict}\n```"

    payload = {
        "username": "SwayZone Command Center",
        "avatar_url": "https://raw.githubusercontent.com/wonderwhy-er/DesktopCommanderMCP/main/icon.png",
        "embeds": [
            {
                "title": "\u2699\ufe0f Project Watchtower: Active Topology",
                "description": desc_primary,
                "color": 195416,
                "timestamp": datetime.utcnow().isoformat() + "Z"
            },
            {
                "title": "\ud83d\udce1 Network Node Expansion Map",
                "description": desc_secondary,
                "color": 3447003,
                "footer": {
                    "text": f"Active Nodes: {len(nodes)} | Model: {OLLAMA_MODEL}",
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