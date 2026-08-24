import asyncio
import os
import aiohttp
import asyncpg
import sys

async def analyze_target():
    db_user = os.environ.get('DB_USER') or "watchtower_admin"
    db_pass = os.environ.get('DB_PASS') or "watchtower_secure_2026"
    db_name = os.environ.get('DB_NAME') or "watchtower_admin"
    
    print("[*] Accessing Watchtower Vault for Phase 5 Synthesis...")
    
    try:
        conn = await asyncpg.connect(user=db_user, password=db_pass, database=db_name, host='127.0.0.1')
        records = await conn.fetch("SELECT platform, artifact FROM recon_data WHERE target = 'karenkaki' AND ingestion_status = 'EXTRACTED'")
        await conn.close()

        if not records:
            print("[!] No extracted data found.")
            return

        print(f"[*] Retrieved {len(records)} verified data streams.")
        print("[*] Initializing Local Exocortex (Ollama -> dolphin-mistral / 8K Context)...")

        # Compile and truncate raw intelligence to prevent context overflow
        raw_intel = ""
        for r in records:
            cleaned_artifact = r['artifact'][:2000] # Hard cap at 2000 chars per platform
            raw_intel += f"\n--- DATA FROM {r['platform'].upper()} ---\n{cleaned_artifact}\n"

        async with aiohttp.ClientSession() as session:
            payload = {
                "model": "dolphin-mistral", # Reverted to the confirmed local model
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a Watchtower Intelligence Analyst. You are reading a STATIC forensic document. DO NOT attempt to visit any URLs. Output strictly in bullet points under: [TECHNICAL SKILLS], [ALIASES], [LOCATIONS], [OPERATIONAL BEHAVIOR]."
                    },
                    {
                        "role": "user",
                        "content": f"Extract facts from this static text dump. Do not apologize. Do not mention links.\n\n<FORENSIC_DATA>\n{raw_intel}\n</FORENSIC_DATA>"
                    }
                ],
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_ctx": 8192 # Maintain the quadrupled context window
                }
            }
            
            async with session.post('http://127.0.0.1:11434/api/chat', json=payload) as response:
                if response.status == 200:
                    result = await response.json()
                    print("\n" + "="*55)
                    print("[+] WATCHTOWER INTELLIGENCE DOSSIER: KARENKAKI")
                    print("="*55)
                    print(result['message']['content'])
                    print("\n[SUCCESS] Phase 5 Synthesis Complete.")
                else:
                    print(f"\n[!] Local Inference Failed: HTTP {response.status}")
                    
    except Exception as e:
        print(f"\n[!!!] CRITICAL FAILURE: {e}")

if __name__ == "__main__":
    asyncio.run(analyze_target())
