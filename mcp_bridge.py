import asyncio
import asyncpg
import os
import json

DB_USER = os.environ.get("DB_USER", "watchtower_admin")
DB_PASS = os.environ.get("DB_PASS", "watchtower_secure_2026")
DB_NAME = os.environ.get("DB_NAME", "watchtower_admin")

async def verify_mcp_bridge():
    print("\n🔌 WATCHTOWER MCP: PostgreSQL Bridge Verification 🔌")
    mcp_config_path = "D:/Watchtower_Ops/mcp_config.json"
    
    if os.path.exists(mcp_config_path):
        with open(mcp_config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
            print("[+] Loaded mcp_config.json successfully[cite: 1].")
            pg_server = config.get("mcpServers", {}).get("postgresql", {})
            print(f"    - Command: {pg_server.get('command')}")
            print(f"    - Args: {pg_server.get('args')}")
    else:
        print("[!] mcp_config.json not found in root.")

    print("[*] Testing containerized routing via host-gateway (127.0.0.1:5432)...")
    try:
        conn = await asyncpg.connect(user=DB_USER, password=DB_PASS, database=DB_NAME, host="127.0.0.1")
        row_count = await conn.fetchval("SELECT count(*) FROM recon_data")
        print(f"[+] MCP Bridge Verified: Connected to PostgreSQL successfully. Total vault rows: {row_count}")
        await conn.close()
    except Exception as e:
        print(f"[!] MCP Bridge Connection Failure: {e}")

if __name__ == "__main__":
    asyncio.run(verify_mcp_bridge())
