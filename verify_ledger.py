import asyncio
import os
import sys
try:
    import asyncpg
except ImportError:
    print("[!] Missing dependencies. Run: pip install asyncpg")
    sys.exit(1)

async def verify_ledger():
    db_user = os.environ.get('DB_USER') or "watchtower_admin"
    db_pass = os.environ.get('DB_PASS') or "watchtower_secure_2026"
    db_name = os.environ.get('DB_NAME') or "watchtower_admin"
    
    try:
        conn = await asyncpg.connect(user=db_user, password=db_pass, database=db_name, host='127.0.0.1')
        records = await conn.fetch("SELECT platform, ingestion_status, length(artifact) as size FROM recon_data WHERE target = 'karenkaki' ORDER BY platform")
        
        print("\n[*] WATCHTOWER VAULT: INTELLIGENCE LEDGER AUDIT")
        print("-" * 55)
        print(f"{'PLATFORM':<15} | {'STATUS':<20} | {'PAYLOAD SIZE'}")
        print("-" * 55)
        
        for r in records:
            size = r['size'] if r['size'] else 0
            print(f"{r['platform']:<15} | {r['ingestion_status']:<20} | {size} bytes")
            
        print("-" * 55)
        await conn.close()
        
    except Exception as e:
        print(f"\n[!!!] CRITICAL FAILURE: {e}")

if __name__ == "__main__":
    asyncio.run(verify_ledger())
