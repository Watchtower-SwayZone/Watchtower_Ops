import sys
import requests
import json
import time

def get_subdomains(domain, max_retries=5):
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Watchtower/1.0'}
    url = f"https://crt.sh/?q={domain}&output=json"
    
    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=headers, timeout=20)
            
            if response.status_code == 200:
                data = response.json()
                subdomains = set()
                for entry in data:
                    raw_names = entry.get("name_value") or entry.get("common_name")
                    if raw_names:
                        for name in raw_names.split('\n'):
                            subdomains.add(name.strip().replace('*.', ''))
                return {"status": "success", "data": sorted(list(subdomains))}
            
            elif response.status_code == 502 or response.status_code == 504:
                # Gateway errors: wait and retry
                wait = (2 ** attempt)
                print(f"[*] Gateway error {response.status_code}. Retrying in {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            
            else:
                return {"status": "error", "message": f"HTTP {response.status_code}"}
                
        except Exception as e:
            time.sleep(2 ** attempt)
            
    return {"status": "error", "message": "Max retries exceeded"}

if __name__ == "__main__":
    domain = sys.argv[1] if len(sys.argv) > 1 else "example.com"
    print(json.dumps(get_subdomains(domain), indent=2))
