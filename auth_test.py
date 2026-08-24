import os
import getpass
import asyncio
import aiohttp

async def scrape_github_authenticated(target_username):
    print("\n🛡️ WATCHTOWER OSINT: Authenticated Ingestion Test 🛡️")
    
    session_cookie = os.environ.get("GITHUB_SESSION")
    
    if not session_cookie:
        print("[!] TIER 1 AUTH FAILED: No GITHUB_SESSION environment variable found.")
        session_cookie = getpass.getpass(prompt="[?] TIER 2 AUTH: Paste your GitHub 'user_session' cookie (Input will be hidden): ")
    
    if not session_cookie:
        print("[-] Aborting: No session cookie provided.")
        return

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Cookie": f"user_session={session_cookie.strip()}"
    }
    
    target_url = f"https://github.com/{target_username}"
    print(f"\n[*] Initiating authenticated scrape against: {target_url}")
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(target_url, headers=headers, timeout=15) as response:
                if response.status == 200:
                    html = await response.text()
                    print(f"[+] Success: Retrieved {len(html)} bytes of authenticated data.")
                    if "Sign in to GitHub" not in html:
                        print("[+] VERIFIED: Bypassed login wall successfully. VIP badge accepted.")
                    else:
                        print("[!] WARNING: Login wall detected. Cookie invalid.")
                else:
                    print(f"[!] HTTP Error: {response.status}")
    except Exception as e:
        print(f"[!] Network Exception: {e}")

if __name__ == "__main__":
    target = input("Enter GitHub target to test [default: torvalds]: ").strip() or "torvalds"
    asyncio.run(scrape_github_authenticated(target))
