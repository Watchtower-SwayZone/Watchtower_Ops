# [Environment: Python Virtual Environment]
import socket
import concurrent.futures
import time

# Top 20 most common/high-risk ports to scan
TARGET_PORTS = [21, 22, 23, 25, 53, 80, 110, 111, 135, 139, 143, 443, 445, 993, 995, 1723, 3306, 3389, 5900, 8080]

def scan_port(ip, port, timeout=1.0):
    """Attempt a TCP connection to a specific port."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            result = s.connect_ex((ip, port))
            if result == 0:
                # Attempt to grab a banner if the port is open
                try:
                    s.sendall(b"HEAD / HTTP/1.0\r\n\r\n")
                    banner = s.recv(1024).decode('utf-8', errors='ignore').strip().split('\n')[0]
                    return port, True, banner[:50]
                except:
                    return port, True, "Open (No Banner)"
            return port, False, None
    except Exception:
        return port, False, None

def interrogate_target(target_ip):
    print(f"[*] Initiating TCP Interrogation against: {target_ip}")
    start_time = time.time()
    open_ports = []

    # Use ThreadPoolExecutor for fast, asynchronous scanning
    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futures = {executor.submit(scan_port, target_ip, port): port for port in TARGET_PORTS}
        for future in concurrent.futures.as_completed(futures):
            port, is_open, banner = future.result()
            if is_open:
                open_ports.append({'port': port, 'banner': banner})

    duration = time.time() - start_time
    print(f"[*] Interrogation complete in {duration:.2f} seconds.")
    
    if not open_ports:
        print("[-] Target appears highly filtered. No standard ports open.")
    else:
        print("[!] DISCOVERED EXPOSURES:")
        for p in sorted(open_ports, key=lambda x: x['port']):
            print(f"    -> Port {p['port']}: {p['banner']}")

    return open_ports

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python local_mesh_scanner.py <TARGET_IP>")
        print("Example: python local_mesh_scanner.py 192.168.68.104") # Your Xbox
        sys.exit(1)
    
    target = sys.argv[1]
    interrogate_target(target)