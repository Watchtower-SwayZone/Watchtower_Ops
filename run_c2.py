import socket
import os
from http.server import HTTPServer, SimpleHTTPRequestHandler

# Set working directory to web root
web_root = r"D:\Watchtower_Ops\TypingMind_C2\src"
if os.path.exists(web_root):
    os.chdir(web_root)

# Request an unallocated port from the kernel
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.bind(('127.0.0.1', 0))
free_port = sock.getsockname()[1]
sock.close()

print(f"\n[+] OS Assigned Open Port: {free_port}")
print(f"[*] Access Dashboard at: http://127.0.0.1:{free_port}\n")

server = HTTPServer(('127.0.0.1', free_port), SimpleHTTPRequestHandler)
try:
    server.serve_forever()
except KeyboardInterrupt:
    print("\n[-] Server stopped.")
