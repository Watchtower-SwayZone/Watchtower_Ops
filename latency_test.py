# [ENV: ISOLATED PYTHON VENV]
import asyncio
import aiohttp
import os
import getpass
import time

async def execute_latency_test():
    # Tier 1 & 2 Authentication Flow
    api_token = os.environ.get('TARGET_API_TOKEN')
    if not api_token:
        api_token = getpass.getpass(prompt="[INPUT REQUIRED] Enter Secure Token (Input will be masked): ")

    # Target endpoint for latency measurement (replace with specific target if needed)
    target_url = "https://discord.com/api/v10/gateway" 
    
    # Secure Header Injection
    headers = {
        "Authorization": f"Bot {api_token}",
        "Content-Type": "application/json"
    }

    print("[*] Initiating secure latency test over encrypted tunnel...")
    start_time = time.perf_counter()
    
    # 0.00 CapEx Budget: utilizing aiohttp for async network operations (ARM64/x64 compatible)
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(target_url, headers=headers) as response:
                latency = time.perf_counter() - start_time
                if response.status == 200:
                    print(f"[+] TCP/TLS Handshake Complete. Target Reached.")
                    print(f"[+] Round-trip Latency: {latency:.4f} seconds")
                else:
                    print(f"[-] HTTP Error Code: {response.status}")
        except Exception as e:
            print(f"[-] Network routing failure: {e}")

if __name__ == "__main__":
    asyncio.run(execute_latency_test())