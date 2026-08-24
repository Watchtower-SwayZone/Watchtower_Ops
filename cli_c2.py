import asyncio
import asyncpg
import aiohttp
import os
import datetime
import json

DB_USER = os.environ.get("DB_USER", "watchtower_admin")
DB_PASS = os.environ.get("DB_PASS", "watchtower_secure_2026")
DB_NAME = os.environ.get("DB_NAME", "watchtower_admin")

async def db_query(target):
    try:
        conn = await asyncpg.connect(user=DB_USER, password=DB_PASS, database=DB_NAME, host="127.0.0.1")
        records = await conn.fetch("SELECT platform, ingestion_status, length(artifact) as byte_size, artifact FROM recon_data WHERE target = $1", target)
        await conn.close()
        return records
    except Exception as e:
        print(f"[!] Database Error: {e}")
        return []

async def run_ollama(target, records):
    raw_intel = ""
    for r in records:
        if r['ingestion_status'] == 'EXTRACTED' and r['artifact']:
            cleaned = r['artifact'][:1000]
            raw_intel += f"\n--- DATA FROM {r['platform'].upper()} ---\n{cleaned}\n"

    if len(raw_intel) < 50:
        return "No data."

    # ENFORCING STRICT JSON SCHEMA
    json_schema = {
        "target_validated": "boolean (False if the text is just a login page, bot-check, or generic boilerplate)",
        "aliases_found": ["array of strings"],
        "physical_locations": ["array of strings (NO URLS)"],
        "operational_urls": ["array of strings"],
        "false_positives_ignored": ["array of strings (e.g. KarenCivil or generic login text)"]
    }

    payload = {
        "model": "dolphin-mistral",
        "format": "json", # FORCE JSON MODE
        "messages": [
            {
                "role": "system", 
                "content": f"You are an automated data validator. Extract facts from the FORENSIC_DATA into this exact JSON schema: {json.dumps(json_schema)}. RULE 1: If a platform's text is just a generic 'Sign In' or 'Password Reset' page, IGNORE IT and log it in false_positives_ignored. RULE 2: URL links go in operational_urls. RULE 3: Do not hallucinate celebrities."
            },
            {
                "role": "user", 
                "content": f"<FORENSIC_DATA>\n{raw_intel}\n</FORENSIC_DATA>"
            }
        ],
        "stream": False,
        "options": {"temperature": 0.0, "num_ctx": 8192}
    }
    
    try:
        timeout = aiohttp.ClientTimeout(total=600)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post('http://127.0.0.1:11434/api/chat', json=payload) as resp:
                if resp.status == 200:
                    res = await resp.json()
                    return res['message']['content']
                return f"Ollama HTTP {resp.status}"
    except Exception as e:
        return f"Ollama Connection Failed: {str(e)}"

def save_dossier(target, content):
    os.makedirs("Dossiers", exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"Dossiers/{target}_dossier_{timestamp}.json"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)
    return filename

def main():
    print("\n🛡️ WATCHTOWER CLI COMMAND CENTER (V6: JSON Schema Interlock) 🛡️")
    target = input("Enter target identifier [default: karenkaki]: ").strip()
    if not target:
        target = "karenkaki"

    print(f"\n[*] Querying PostgreSQL Vault for target: {target}...")
    records = asyncio.run(db_query(target))

    if not records:
        print(f"[!] No records found.")
        return
    
    choice = input("\n[?] Execute deep AI synthesis on raw payloads via Ollama? (y/n): ").strip().lower()
    if choice == 'y':
        print("\n[*] Processing raw artifacts via dolphin-mistral (JSON Mode Active)...")
        dossier = asyncio.run(run_ollama(target, records))
        
        print("\n================ SYNTHESIZED DOSSIER (JSON) ================")
        try:
            # Pretty print the JSON output
            parsed = json.loads(dossier)
            print(json.dumps(parsed, indent=4))
        except:
            print(dossier)
        print("=====================================================\n")
        
        saved_path = save_dossier(target, dossier)
        print(f"[+] Hardened JSON Dossier archived to: {saved_path}")

if __name__ == "__main__":
    main()
