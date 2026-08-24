import os
import sys
import json
import urllib.request
from datetime import datetime

# Enforce secure credentials mapping per PoLP framework
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")
WORKSPACE_DIR = os.path.dirname(os.path.realpath(__file__))
LEDGER_PATH = os.path.join(WORKSPACE_DIR, "Watchtower_Final_Baseline.csv")

def load_baseline():
    if not os.path.exists(LEDGER_PATH):
        sys.stderr.write(f"[-] Ledger missing at: {LEDGER_PATH}\n")
        return []
    nodes = []
    try:
        with open(LEDGER_PATH, mode='r', encoding='utf-8') as f:
            lines = [line.strip() for line in f if line.strip()]
        if not lines:
            return []
        
        clean_lines = []
        for line in lines:
            if '---' in line or line.startswith('==='):
                continue
            clean_lines.append(line)
        
        if not clean_lines:
            return []
        
        header_line = clean_lines[0]
        if '|' in header_line:
            headers = [h.strip() for h in header_line.split('|') if h.strip()]
            is_pipe_separated = True
        else:
            headers = [h.strip() for h in header_line.split(',') if h.strip()]
            is_pipe_separated = False
        
        for line in clean_lines[1:]:
            if is_pipe_separated:
                parts = [p.strip() for p in line.split('|')]
                if len(parts) >= 2:
                    if parts[0] == '':
                        parts = parts[1:]
                    if parts[-1] == '':
                        parts = parts[:-1]
                    row = dict(zip(headers, parts))
                    if row.get('IP'):
                        nodes.append(row)
            else:
                parts = [p.strip() for p in line.split(',')]
                row = dict(zip(headers, parts))
                if row.get('IP'):
                    nodes.append(row)
    except Exception as e:
        sys.stderr.write(f"[-] Critical exception during ledger parse: {e}\n")
    return nodes

def send_to_discord():
    if not WEBHOOK_URL:
        sys.stderr.write("[-] CRITICAL: DISCORD_WEBHOOK_URL environment variable is missing or empty. Aborting.\n")
        sys.exit(1)
        
    nodes = load_baseline()
    if not nodes:
        sys.stderr.write("[-] Baseline registry is empty. Aborting Discord dispatch.\n")
        return
    
    core_infra = []
    mobile_targets = []
    unmapped_nodes = []
    
    for node in nodes:
        ip = node.get('IP', '').strip().replace(' ', '')
        host = node.get('Hostname', '').strip()
        status = node.get('Status', 'Clear').strip()
        
        node_info = {"ip": ip, "host": host, "status": status}
        
        if "Gateway" in host or "Base_Station" in host or ip in ["192.168.68.1", "192.168.68.107", "192.168.68.110"]:
            core_infra.append(node_info)
        elif any(t in host for t in ["Edge", "Monitor", "Xbox", "Tab", "TV"]) or ip in ["192.168.68.109", "192.168.68.113", "192.168.68.104", "192.168.68.52"]:
            mobile_targets.append(node_info)
        else:
            unmapped_nodes.append(node_info)

    desc = "### 🛰️ SWAYZONE TOPOLOGICAL SWEEP COMPLETE\n"
    desc += "**Active Subnet Segment:** `192.168.68.0/24`\n"
    desc += "**Personal Intelligence:** `SwayZone Cognitive Engine Activated`\n\n"
    
    desc += "**🔒 CORE INFRASTRUCTURE**\n"
    for node in core_infra:
        desc += f"• `{node['ip']}` | **{node['host']}** (🟢 `{node['status']}`)\n"
        
    desc += "\n**📱 MOBILE & HUD EDGE TARGETS**\n"
    for node in mobile_targets:
        desc += f"• `{node['ip']}` | **{node['host']}** (🔵 `{node['status']}`)\n"
        
    if unmapped_nodes:
        desc += f"\n**📡 UNMAPPED NETWORK LEFTOVERS**\n"
        for node in unmapped_nodes[:8]:
            desc += f"• `{node['ip']}` | **{node['host']}** (⚪ `{node['status']}`)\n"
        if len(unmapped_nodes) > 8:
            desc += f"\n*...and {len(unmapped_nodes) - 8} other nodes synchronized to the baseline.*"

    payload = {
        "username": "SwayZone Command Center",
        "avatar_url": "https://raw.githubusercontent.com/wonderwhy-er/DesktopCommanderMCP/main/icon.png",
        "embeds": [{
            "title": "⚙️ Project Watchtower: Mesh Sync Synchronized",
            "description": desc,
            "color": 195416,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "footer": {
                "text": f"Active Nodes Discovered: {len(nodes)} | Sovereign Control State",
                "icon_url": "https://cdn.jsdelivr.net/npm/simple-icons@v7/icons/knowledgebase.svg"
            }
        }]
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
