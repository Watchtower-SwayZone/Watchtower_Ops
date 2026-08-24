import os
import getpass
import asyncio
import aiohttp
import asyncpg

DB_USER = os.environ.get("DB_USER", "watchtower_admin")
DB_PASS = os.environ.get("DB_PASS", "watchtower_secure_2026")
DB_NAME = os.environ.get("DB_NAME", "watchtower_admin")

async def ingest_to_vault(target, platform, status, artifact):
    try:
        conn = await asyncpg.connect(user=DB_USER, password=DB_PASS, database=DB_NAME, host="127.0.0.1")
        
        # Check if record exists
        exists = await conn.fetchval("SELECT 1 FROM recon_data WHERE target = $1 AND platform = $2", target, platform)
        
        if exists:
            await conn.execute("""
                UPDATE recon_data 
                SET ingestion_status = $1, artifact = $2
                WHERE target = $3 AND platform = $4
            """, status, artifact, target, platform)
            print(f"[+] Vault Updated: Overwrote existing {platform} record for '{target}'.")
        else:
            await conn.execute("""
                INSERT INTO recon_data (target, platform, ingestion_status, artifact)
                VALUES ($1, $2, $3, $4)
            """, target, platform, status, artifact)
            print(f"[+] Vault Inserted: Created new {platform} record for '{target}'.")
            
        await conn.close()
    except Exception as e:
        print(f"[!] Database Write Error: {e}")

async def scrape_and_ingest(target_username):
    print("\n🛡️ WATCHTOWER OSINT: Production Ingestion Pipeline 🛡️")
    
    session_cookie = os.environ.get("GITHUB_SESSION")
    if not session_cookie:
        print("[!] TIER 1 AUTH FAILED: No GITHUB_SESSION environment variable found.")
        session_cookie = getpass.getpass(prompt="[?] TIER 2 AUTH: Paste your GitHub 'user_session' cookie (Input hidden): ")
    
    if not session_cookie:
        print("[-] Aborting: No session cookie.")
        return

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Cookie": f"user_session={session_cookie.strip()}"
    }
    
    target_url = f"https://github.com/{target_username}"
    print(f"[*] Authenticated Recon Initiated: {target_url}")
    
    max_retries = 3
    base_delay = 2
    
    async with aiohttp.ClientSession() as session:
        for attempt in range(max_retries):
            try:
                async with session.get(target_url, headers=headers, timeout=15) as response:
                    if response.status == 200:
                        html = await response.text()
                        if "Sign in to GitHub" not in html:
                            print(f"[+] Payload Acquired: {len(html)} bytes. Pushing to vault...")
                            await ingest_to_vault(target_username, 'github', 'EXTRACTED', html)
                            return
                        else:
                            print("[!] Auth Wall hit. Token invalid or expired.")
                            await ingest_to_vault(target_username, 'github', 'AUTH_FAILED', '')
                            return
                    elif response.status == 429:
                        delay = base_delay * (2 ** attempt)
                        print(f"[!] HTTP 429 Rate Limit Hit. Backing off for {delay} seconds...")
                        await asyncio.sleep(delay)
                        continue
                    elif response.status == 404:
                        print(f"[-] Target {target_username} not found (HTTP 404).")
                        await ingest_to_vault(target_username, 'github', 'NOT_FOUND', '')
                        return
                    else:
                        print(f"[!] HTTP Error: {response.status}")
                        return
            except Exception as e:
                print(f"[!] Network Exception (Attempt {attempt + 1}): {e}")
                await asyncio.sleep(base_delay)
        
        print("[-] Max retries exceeded. Aborting.")
        await ingest_to_vault(target_username, 'github', 'FAILED', '')

if __name__ == "__main__":
    target = input("Enter target to ingest [default: KsiSway]: ").strip() or "KsiSway"
    asyncio.run(scrape_and_ingest(target))
