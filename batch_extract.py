import asyncio
import asyncpg
import os
import json
import datetime
from pathlib import Path
from bs4 import BeautifulSoup

DB_USER = os.environ.get("DB_USER", "watchtower_admin")
DB_PASS = os.environ.get("DB_PASS", "watchtower_secure_2026")
DB_NAME = os.environ.get("DB_NAME", "watchtower_admin")

DOSSIERS_PATH = Path("D:/Watchtower_Ops/Dossiers")
DOSSIERS_PATH.mkdir(exist_ok=True, parents=True)

async def batch_extract():
    print("\n⚡ WATCHTOWER OSINT: High-Speed Batch Extractor ⚡")
    print("[*] Connecting to PostgreSQL vault...")
    
    conn = await asyncpg.connect(user=DB_USER, password=DB_PASS, database=DB_NAME, host="127.0.0.1")
    records = await conn.fetch("SELECT target, artifact FROM recon_data WHERE ingestion_status = 'EXTRACTED'")
    await conn.close()
    
    if not records:
        print("[-] No extracted payloads found in vault.")
        return

    print(f"[+] Loaded {len(records)} raw artifacts for processing.")
    
    for row in records:
        target = row['target']
        html = row['artifact']
        
        # print(f"[*] Parsing DOM for target: {target}...")
        soup = BeautifulSoup(html, 'html.parser')
        
        extracted = {
            "target_validated": True,
            "target": target,
            "page_title": soup.title.string.strip() if soup.title else "Unknown",
            "aliases": [],
            "operational_urls": [],
            "repositories": []
        }

        urls = set()
        for a in soup.find_all('a', href=True):
            href = a['href']
            if href.startswith('http') and 'github.com' in href:
                urls.add(href)
        extracted["operational_urls"] = sorted(list(urls))[:20]

        repos = set()
        for repo_tag in soup.select('a[itemprop="name codeRepository"], .wb-break-all'):
            text = repo_tag.get_text(strip=True)
            if text and len(text) < 50:
                repos.add(text)
        extracted["repositories"] = sorted(list(repos))[:15]

        vcard = soup.select_one('.p-name, .p-nickname')
        if vcard:
            extracted["aliases"].append(vcard.get_text(strip=True))

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = DOSSIERS_PATH / f"{target}_dossier_{timestamp}.json"
        
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(extracted, f, indent=2)
            
        print(f"[+] Dossier generated: {filename.name}")

    print("\n[+] Batch extraction complete. All targets processed and archived.")

if __name__ == "__main__":
    asyncio.run(batch_extract())
