import os
import subprocess
import time

PORT = 50880
TOKEN = "fRYntVbAbCbVWEZN_jDjC"

def kill_port_owner(port):
    print(f"[*] Sweeping Port {port} for zombie processes...")
    try:
        # Scan for Process IDs locking the target port
        output = subprocess.check_output(f"netstat -ano | findstr :{port}", shell=True).decode()
        lines = output.strip().split('\n')
        for line in lines:
            if 'LISTENING' in line:
                pid = line.strip().split()[-1]
                if pid != "0":
                    print(f"[*] Neutralizing PID {pid}...")
                    subprocess.run(f"taskkill /F /PID {pid}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    time.sleep(1)
    except subprocess.CalledProcessError:
        print("[*] Port is clear.")

def boot_mcp():
    kill_port_owner(PORT)

    print("[+] Enforcing strict IPv4 loopback routing (Bypassing Windows IPv6 blocks)...")
    # Force Node.js to prioritize IPv4 to neutralize the TypingMind localhost bug
    os.environ["NODE_OPTIONS"] = "--dns-result-order=ipv4first"
    os.environ["PORT"] = str(PORT)

    while True:
        print(f"[+] Igniting MCP Server: npx @typingmind/mcp@latest {TOKEN}")
        try:
            subprocess.run(f"npx -y @typingmind/mcp@latest {TOKEN}", shell=True)
            print("[!] Server process crashed. Auto-recovering in 2 seconds...")
            time.sleep(2)
            kill_port_owner(PORT)
        except KeyboardInterrupt:
            print("\n[*] Manual termination received. Port secured.")
            break

if __name__ == "__main__":
    boot_mcp()
