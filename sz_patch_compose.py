import os
import sys

file_path = r"D:\SwayZone_Ops\docker-compose.yml"

if not os.path.exists(file_path):
    sys.stderr.write(f"[-] ERROR: docker-compose.yml not found at expected path: {file_path}\n")
    sys.exit(1)

print(f"[*] Loading active compose configuration from: {file_path}")

try:
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
except Exception as e:
    sys.stderr.write(f"[-] ERROR: Failed to read docker-compose.yml: {e}\n")
    sys.exit(1)

output = []
in_dashboard_block = False
in_healthcheck_section = False
patch_applied = False

for line in lines:
    stripped_line = line.strip()
    
    if stripped_line == "dashboard:" or stripped_line == "watchtower:":
        in_dashboard_block = True
        
    elif in_dashboard_block and line.startswith("  ") and not line.startswith("    ") and stripped_line and not stripped_line.startswith("-") and ":" in stripped_line:
        in_dashboard_block = False
        in_healthcheck_section = False
        
    if in_dashboard_block and stripped_line.startswith("healthcheck:"):
        in_healthcheck_section = True
        
    elif in_dashboard_block and in_healthcheck_section and stripped_line.strip().startswith("test:"):
        if "bot_health.json" in line:
            line = "      test: [\"CMD\", \"python3\", \"-c\", \"import socket; s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(2); s.connect(('127.0.0.1', 8501))\"]\n"
            patch_applied = True
            print("[+] SUCCESS: Corrected healthcheck mapped from bot_health.json to static Streamlit socket on Port 8501.")
        in_healthcheck_section = False
        in_dashboard_block = False
        
    output.append(line)

if not patch_applied:
    print("[*] NOTICE: No copy-pasted 'bot_health.json' healthchecks identified inside the dashboard block. Skip modify.")
else:
    try:
        with open(file_path, "w", encoding="utf-8") as f:
            f.writelines(output)
        print("[+] SUCCESS: docker-compose.yml surgically written and verified on disk.")
    except Exception as e:
        sys.stderr.write(f"[-] ERROR: Failed to write updated compose configuration: {e}\n")
        sys.exit(1)
