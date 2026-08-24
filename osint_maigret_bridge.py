"""
Watchtower Ops - OSINT Target Acquisition Bridge
Module: osint_maigret_bridge.py
Purpose: In-Memory Maigret Compilation + PostgreSQL + Discord Telemetry (Patched)
"""

import asyncio
import sys
import json
import logging
from pathlib import Path
import datetime

try:
    import asyncpg
    import maigret
    import aiohttp
    from maigret.sites import MaigretDatabase
except ImportError as e:
    print(f"[!] Core dependency missing: {str(e)}")
    sys.exit(1)

# --- Command Center Configuration ---
DB_CONFIG = "postgresql://user:password@localhost:5432/watchtower"
DB_SSL_MODE = "disable"
WEBHOOK_URL = "YOUR_DISCORD_WEBHOOK_URL_HERE"
MAX_SITES_TRACKED = 500  
TIMEOUT_POOL = 90.0      

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger('maigret')
logger.setLevel(logging.CRITICAL)

def normalize_result(site_data):
    """Normalizes Maigret object/dict structures into a standard dictionary."""
    if isinstance(site_data, dict):
        status_val = site_data.get('status', {})
        status_str = status_val.get('status', str(status_val)) if isinstance(status_val, dict) else str(status_val)
        return {
            'is_found': 'found' in status_str.lower(),
            'url': site_data.get('url_user', 'N/A'),
            'tags': site_data.get('tags', [])
        }
    
    # Handle native MaigretCheckResult object
    is_found = False
    if hasattr(site_data, 'status'):
        status_obj = site_data.status
        if hasattr(status_obj, 'is_found'):
            is_found = status_obj.is_found()
        elif hasattr(status_obj, 'name'):
            is_found = 'found' in str(status_obj.name).lower()
        else:
            is_found = 'found' in str(status_obj).lower()

    return {
        'is_found': is_found,
        'url': getattr(site_data, 'url_user', 'N/A'),
        'tags': getattr(site_data, 'tags', [])
    }

async def dispatch_webhook(target_handle: str, found_count: int, results: dict):
    """Fires a non-blocking telemetry alert to the SwayZone C2."""
    if not WEBHOOK_URL or WEBHOOK_URL == "YOUR_DISCORD_WEBHOOK_URL_HERE":
        return

    preview_urls = []
    for site, data in results.items():
        norm = normalize_result(data)
        if norm['is_found']:
            preview_urls.append(f"[{site}]({norm['url']})")
            if len(preview_urls) >= 3:
                break
                
    description = f"**{found_count}** active vectors identified.\n\n" + "\n".join(preview_urls)
    if found_count > 3:
        description += f"\n*...and {found_count - 3} more.*"

    payload = {
        "content": f"🚨 **WATCHTOWER ALERT** 🚨\nNew OSINT profile data acquired for target: {target_handle}",
        "embeds": [{
            "title": "Intelligence Sweep Complete",
            "description": description,
            "color": 16711680 
        }]
    }

    try:
        async with aiohttp.ClientSession() as session:
            await session.post(WEBHOOK_URL, json=payload)
            print("[+] SwayZone Telemetry: Webhook fired successfully.")
    except Exception as e:
        print(f"[!] Webhook Dispatch Failed: {e}")

async def initialize_warehouse_schema(conn) -> None:
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS public.targets (
            id SERIAL PRIMARY KEY,
            username VARCHAR(255) NOT NULL,
            site_name VARCHAR(100) NOT NULL,
            url VARCHAR(500) NOT NULL,
            status VARCHAR(50) NOT NULL,
            tags JSONB,
            extracted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
        );
    """)
    await conn.execute("CREATE INDEX IF NOT EXISTS idx_targets_username ON public.targets(username);")

async def commit_records_to_warehouse(username: str, results: dict) -> int:
    records_saved = 0
    try:
        pool = await asyncpg.create_pool(dsn=DB_CONFIG, ssl=DB_SSL_MODE if DB_SSL_MODE == "require" else False)
        async with pool.acquire() as conn:
            await initialize_warehouse_schema(conn)
            async with conn.transaction():
                for site_name, site_data in results.items():
                    norm = normalize_result(site_data)
                    if norm['is_found']:
                        await conn.execute("""
                            INSERT INTO public.targets (username, site_name, url, status, tags, extracted_at)
                            VALUES (, , , , , )
                        """, username, site_name, norm['url'], 'FOUND', json.dumps(norm['tags']), datetime.datetime.now(datetime.timezone.utc))
                        records_saved += 1
                        
        await pool.close()
        return records_saved
    except Exception as db_err:
        print(f"[!] Database insertion failed: {str(db_err)}")
        return -1

def emergency_local_dump(username: str, results: dict) -> None:
    dump_filename = f"emergency_dump_{username}_{int(datetime.datetime.now().timestamp())}.json"
    print(f"[!] Activating local fallback storage: {dump_filename}")
    sanitized = {k: {"url": normalize_result(v)['url'], "tags": normalize_result(v)['tags']} for k, v in results.items() if normalize_result(v)['is_found']}
    with open(dump_filename, "w", encoding="utf-8") as f:
        json.dump(sanitized, f, indent=4, default=str)

async def main():
    if len(sys.argv) < 2:
        print("[!] Input validation error: Target username positional argument required.")
        return

    target_handle = sys.argv[1]
    print(f"[*] Starting Watchtower Target Search for: {target_handle}")

    db_file_path = Path("data.json")
    if not db_file_path.exists():
        db_file_path = Path(maigret.__file__).parent / "resources" / "data.json"

    if not db_file_path.exists():
        print(f"[!] Critical Configuration Error: Maigret database file not found.")
        return

    maigret_db = MaigretDatabase().load_from_path(str(db_file_path))
    monitored_sites = maigret_db.ranked_sites_dict(top=MAX_SITES_TRACKED)

    try:
        raw_results = await asyncio.wait_for(
            maigret.search(
                username=target_handle,
                site_dict=monitored_sites,
                timeout=10,
                logger=logger,
                id_type="username"
            ),
            timeout=TIMEOUT_POOL
        )
    except asyncio.TimeoutError:
        print(f"[!] Processing Timeout: Search run hit the {TIMEOUT_POOL}s global limit.")
        return
    except Exception as search_fault:
        print(f"[!] Internal Search Failure: {str(search_fault)}")
        return

    # Utilize our new normalization logic here
    found_profiles = [k for k, v in raw_results.items() if normalize_result(v)['is_found']]
    print(f"[+] Scan complete. Located {len(found_profiles)} active profile points.")

    if not found_profiles:
        return

    commit_status = await commit_records_to_warehouse(target_handle, raw_results)
    if commit_status < 0:
        emergency_local_dump(target_handle, raw_results)
    else:
        print(f"[+] Success: Persistent database update updated {commit_status} target vectors.")
        await dispatch_webhook(target_handle, len(found_profiles), raw_results)

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"[!] Unhandled Execution Exception: {str(e)}")
