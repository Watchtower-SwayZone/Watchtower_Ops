import os
import getpass
import asyncio
import aiohttp
import asyncpg
from pathlib import Path

DB_USER = os.environ.get("DB_USER", "watchtower_admin")
DB_PASS = os.environ.get("DB_PASS", "watchtower_secure_2026")
DB_NAME = os.environ.get("DB_NAME", "watchtower_admin")

async def process_target(session, sem, target, headers, pool):
    async with sem:
        target_clean = target.strip().lstrip('\ufeff')
        target_url = f"https://github.com/{target_clean}"
        print(f"[*] Recon Target: {target_url}")
        
        max_retries = 3
        base_delay = 2
        
        for attempt in range(max_retries):
            try:
                async with session.get(target_url, headers=headers, timeout=15) as response:
                    if response.status == 200:
                        html = await response.text()
                        status = "EXTRACTED" if ("Sign in to GitHub" not in html or len(html) >= 10000) else "AUTH_WALL"
                        artifact = html if status == "EXTRACTED" else ""
                        
                        async with pool.acquire() as conn:
                            exists = await conn.fetchval("SELECT 1 FROM recon_data WHERE target = $1 AND platform = $2", target_clean, 'github')
                            if exists:
                                await conn.execute("UPDATE recon_data SET ingestion_status = $1, artifact = $2 WHERE target = $3 AND platform = $4", status, artifact, target_clean, 'github')
                            else:
                                await conn.execute("INSERT INTO recon_data (target, platform, ingestion_status, artifact) VALUES ($1, $2, $3, $4)", target_clean, 'github', status, artifact)
                        
                        print(f"[+] Success [{target_clean}]: Status -> {status} ({len(artifact)} bytes)")
                        return
                    elif response.status == 429:
                        delay = base_delay * (2 ** attempt)
                        print(f"[!] Rate limit (429) on {target_clean}. Backing off {delay}s...")
                        await asyncio.sleep(delay)
                        continue
                    elif response.status == 404:
                        print(f"[-] Target {target_clean} not found (404).")
                        async with pool.acquire() as conn:
                            await conn.execute("INSERT INTO recon_data (target, platform, ingestion_status, artifact) VALUES ($1, $2, $3, $4) ON CONFLICT DO NOTHING", target_clean, 'github', 'NOT_FOUND', '')
                        return
                    else:
                        print(f"[!] HTTP Error {response.status} for {target_clean}")
                        return
            except Exception as e:
                print(f"[!] Error on {target_clean} (Attempt {attempt+1}): {e}")
                await asyncio.sleep(base_delay)

async def main():
    print("\n🛡️ WATCHTOWER OSINT: Sanitized Batch Recon Pipeline 🛡️")
    session_cookie = os.environ.get("GITHUB_SESSION")
    if not session_cookie:
        session_cookie = getpass.getpass(prompt="[?] TIER 2 AUTH: Paste GitHub 'user_session' cookie: ")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Cookie": f"user_session={session_cookie.strip()}"
    }
    
    targets_file = Path("D:/Watchtower_Ops/targets.txt")
    if not targets_file.exists():
        print("[!] targets.txt not found.")
        return
        
    # Read with utf-8-sig to auto-strip BOM
    raw_content = targets_file.read_text(encoding="utf-8-sig")
    targets = [t.strip().lstrip('\ufeff') for t in raw_content.splitlines() if t.strip()]
    print(f"[*] Loaded {len(targets)} sanitized targets from manifest.")
    
    pool = await asyncpg.create_pool(user=DB_USER, password=DB_PASS, database=DB_NAME, host="127.0.0.1", min_size=1, max_size=5)
    sem = asyncio.Semaphore(3)
    
    async with aiohttp.ClientSession() as session:
        tasks = [process_target(session, sem, t, headers, pool) for t in targets]
        await asyncio.gather(*tasks)
        
    await pool.close()
    print("[+] Sanitized batch reconnaissance sweep completed successfully.")

if __name__ == "__main__":
    asyncio.run(main())
