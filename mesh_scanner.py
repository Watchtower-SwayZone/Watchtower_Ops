import asyncio
import sys
import time

KNOWN_DEVICES = {
    "192.168.68.1": "Deco XE75-PRO Gateway",
    "192.168.68.52": "Samsung Tab A8 (Rooted)",
    "192.168.68.65": "BLU Phone",
    "192.168.68.104": "Xbox Series S",
    "192.168.68.109": "Samsung S25 Edge",
    "192.168.68.110": "OptiPlex 3050 (Server)",
    "192.168.68.113": "Samsung SmartMonitor",
    "192.168.68.114": "Samsung SmartTV"
}

PORTS_TO_CHECK = [80, 443, 8000, 22, 445]

async def check_host(ip: str, semaphore: asyncio.Semaphore):
    async with semaphore:
        for port in PORTS_TO_CHECK:
            try:
                _, writer = await asyncio.wait_for(
                    asyncio.open_connection(ip, port), timeout=0.2
                )
                writer.close()
                await writer.wait_closed()
                return ip, port
            except (asyncio.TimeoutError, ConnectionRefusedError, OSError):
                continue
        return None

async def scan_subnet():
    subnet = "192.168.68."
    semaphore = asyncio.Semaphore(100)
    
    start_time = time.time()
    tasks = [check_host(f"{subnet}{i}", semaphore) for i in range(1, 255)]
    results = await asyncio.gather(*tasks)
    
    active_hosts = [r for r in results if r is not None]
    duration = time.time() - start_time
    
    print(f"Sweep complete in {duration:.2f}s. Active nodes: {len(active_hosts)}")
    print(f"{'IP ADDRESS':<18} | {'OPEN PORT':<10} | {'IDENTIFICATION'}")
    print("-" * 55)
    
    for ip, port in active_hosts:
        label = KNOWN_DEVICES.get(ip, "Unknown / Dynamic Node")
        print(f"{ip:<18} | {port:<10} | {label}")

if __name__ == "__main__":
    asyncio.run(scan_subnet())
