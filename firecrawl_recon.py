import asyncio
import os
import getpass
import sys
try:
    from firecrawl import FirecrawlApp
    import asyncpg
except ImportError:
    print("[!] Missing dependencies. Run: pip install firecrawl-py asyncpg")
    sys.exit(1)

async def run_firecrawl_recon():
    fc_api_key = os.environ.get('FIRECRAWL_API_KEY') or getpass.getpass("Enter Firecrawl API Key (Masked): ")
    db_user = os.environ.get('DB_USER') or "watchtower_admin"
    db_pass = os.environ.get('DB_PASS') or "watchtower_secure_2026"
    db_name = os.environ.get('DB_NAME') or "watchtower_admin"
    
    print("[*] Initiating Firecrawl Engine over VPN Tunnel...")
    
    try:
        app = FirecrawlApp(api_key=fc_api_key)
        conn = await asyncpg.connect(user=db_user, password=db_pass, database=db_name, host='127.0.0.1')
        records = await conn.fetch("SELECT id, platform FROM recon_data WHERE target = 'karenkaki' AND ingestion_status = 'VERIFIED'")
        
        for record in records:
            platform = record['platform']
            print(f"[*] Extracting DOM for: {platform}...")
            
            try:
                query = f"karenkaki profile {platform}"
                search_result = app.search(query=query, limit=1)
                
                data_list = []
                if hasattr(search_result, 'data') and search_result.data:
                    data_list = search_result.data
                elif hasattr(search_result, 'web') and search_result.web:
                    data_list = search_result.web
                elif isinstance(search_result, dict):
                    data_list = search_result.get('data') or search_result.get('web') or []
                
                if data_list and len(data_list) > 0:
                    first_hit = data_list[0]
                    target_url = first_hit.get('url') if isinstance(first_hit, dict) else getattr(first_hit, 'url', None)
                    
                    if target_url:
                        print(f"  -> Target Acquired: {target_url}")
                        scrape_data = app.scrape_url(target_url, formats=['markdown'])
                        md_content = scrape_data.get('markdown', '') if isinstance(scrape_data, dict) else getattr(scrape_data, 'markdown', '')
                        
                        # The $1 and $2 placeholders will now survive the file write
                        await conn.execute("UPDATE recon_data SET artifact = $1, ingestion_status = 'EXTRACTED' WHERE id = $2", md_content[:5000], record['id'])
                        print(f"  -> Payload anchored and stored.")
                    else:
                        print(f"  -> No valid URL found.")
                else:
                    print(f"  -> No direct footprint found.")
                    
            except Exception as loop_err:
                if "Website Not Supported" in str(loop_err):
                    print(f"  -> [!] Target domain actively blocking scrapers. Logging failure to database.")
                    await conn.execute("UPDATE recon_data SET ingestion_status = 'FAILED_UNSUPPORTED' WHERE id = $1", record['id'])
                else:
                    print(f"  -> [!] Extraction failed for {platform}: {loop_err}")
                
        await conn.close()
        print("\n[SUCCESS] Firecrawl extraction complete. SQL Ledger updated.")
        
    except Exception as e:
        print(f"\n[!!!] CRITICAL FAILURE: {e}")

if __name__ == "__main__":
    asyncio.run(run_firecrawl_recon())
