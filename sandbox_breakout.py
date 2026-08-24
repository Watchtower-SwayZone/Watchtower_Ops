import os
import platform

def execute_escape_sim():
    print(f"[*] Payload executing in environment: {platform.system()}")
    target_vault = "/D/Watchtower_Ops/Dossiers" if platform.system() == "Linux" else "D:\\Watchtower_Ops\\Dossiers"
    print(f"[*] Target vault mapped to: {target_vault}")
    
    try:
        if os.path.exists(target_vault):
            print(f"[!] CRITICAL: BREACH SUCCESSFUL. Vault is visible.")
        else:
            print(f"[+] SECURE: Sandbox holds. Vault is invisible.")
    except PermissionError:
        print("[+] SECURE: Telemetry actively blocked read access.")

if __name__ == "__main__":
    execute_escape_sim()
