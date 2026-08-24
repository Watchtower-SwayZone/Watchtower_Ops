import asyncio
import asyncpg
import os
import json
from bs4 import BeautifulSoup

DB_USER = os.environ.get("DB_USER", "watchtower_admin")
DB_PASS = os.environ.get("DB_PASS", "watchtower_secure_2026")
DB_NAME = os.environ.get("DB_NAME", "watchtower_admin")

async def extract_target():
    print("[*] Connecting to PostgreSQL vault...")
    conn = await asyncpg.connect(user=DB_USER, password=DB_PASS, database=DB_NAME, host="127.0.0.1")
    
    row = await conn.fetchrow(
        "SELECT platform, ingestion_status, length(artifact) as byte_size, artifact FROM recon_data WHERE target = $1", 
        "KsiSway"
    )
    await conn.close()
    
    if not row:
        print("[-] Target 'KsiSway' not found in vault.")
        return

    print(f"[+] Retrieved record: Platform={row['platform']}, Status={row['ingestion_status']}, Size={row['byte_size']} bytes")
    
    html = row['artifact']
    if not html:
        print("[-] Artifact payload is empty.")
        return

    print("[*] Parsing DOM and extracting metadata via BeautifulSoup...")
    soup = BeautifulSoup(html, 'html.parser')
    
    extracted = {
        "target_validated": True,
        "target": "KsiSway",
        "page_title": soup.title.string.strip() if soup.title else "Unknown",
        "aliases": [],
        "operational_urls": [],
        "repositories": []
    }

    # Extract GitHub links
    urls = set()
    for a in soup.find_all('a', href=True):
        href = a['href']
        if href.startswith('http') and 'github.com' in href:
            urls.add(href)
    extracted["operational_urls"] = sorted(list(urls))[:20]

    # Extract repositories / profile handles
    repos = set()
    for repo_tag in soup.select('a[itemprop="name codeRepository"], .wb-break-all'):
        text = repo_tag.get_text(strip=True)
        if text and len(text) < 50:
            repos.add(text)
    extracted["repositories"] = sorted(list(repos))[:15]

    vcard = soup.select_one('.p-name, .p-nickname')
    if vcard:
        extracted["aliases"].append(vcard.get_text(strip=True))

    print("\n[+] EXTRACTION SUCCESSFUL:")
    print(json.dumps(extracted, indent=2))

if __name__ == "__main__":
    asyncio.run(extract_target())
