import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime

class TacticalWebhookHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        print("\n" + "="*70)
        print(f"[*] [{timestamp}] INBOUND EXOCORTEX TELEMETRY DETECTED")
        print("="*70)
        print(f"SOURCE IP : {self.client_address[0]}")
        print(f"PAYLOAD   : {content_length} bytes")
        print("-" * 70)
        
        try:
            payload = json.loads(post_data)
            # Pretty-print the intercepted JSON
            print(json.dumps(payload, indent=4))
        except json.JSONDecodeError:
            print("[!] Raw Payload (Non-JSON):")
            print(post_data.decode('utf-8'))
            
        print("="*70 + "\n")
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(b'{"status": "ACK", "directive": "receipt_confirmed"}')

    # Suppress default HTTP server logging to keep the console clean
    def log_message(self, format, *args):
        pass

def run_tactical_receiver(port=8000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, TacticalWebhookHandler)
    print("======================================================================")
    print("      WATCHTOWER C2: MOCK WEBHOOK LISTENER ACTIVE")
    print(f"      BIND PORT: {port} | WAITING FOR INFLUXDB TRIPWIRE...")
    print("======================================================================")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[*] Manual Override Initiated. Receiver shutdown.")
    httpd.server_close()

if __name__ == '__main__':
    run_tactical_receiver()
