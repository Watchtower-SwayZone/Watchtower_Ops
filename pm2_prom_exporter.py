# pm2_prom_exporter.py
from http.server import BaseHTTPRequestHandler, HTTPServer
import json, subprocess, time
from prometheus_client import CollectorRegistry, Gauge, generate_latest, CONTENT_TYPE_LATEST

PORT = 9105
registry = CollectorRegistry()
g_up = Gauge('pm2_process_up', 'PM2 process up (1 up, 0 down)', ['process'], registry=registry)
g_restarts = Gauge('pm2_restarts_total', 'PM2 process restart count', ['process'], registry=registry)
g_uptime = Gauge('pm2_uptime_seconds', 'PM2 process uptime seconds', ['process'], registry=registry)

def collect_pm2():
    try:
        out = subprocess.check_output(['pm2', 'jlist'], universal_newlines=True)
        data = json.loads(out)
        for proc in data:
            name = proc.get('name') or proc.get('pm2_env', {}).get('name', 'unknown')
            pm2_env = proc.get('pm2_env', {})
            status = pm2_env.get('status', '')
            restart = pm2_env.get('restart_time', 0)
            pm_uptime = pm2_env.get('pm_uptime', 0)
            up = 1 if status == 'online' else 0
            g_up.labels(process=name).set(up)
            g_restarts.labels(process=name).set(restart)
            if pm_uptime:
                g_uptime.labels(process=name).set((int(time.time()*1000) - int(pm_uptime))/1000.0)
    except Exception:
        pass

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/metrics':
            collect_pm2()
            output = generate_latest(registry)
            self.send_response(200)
            self.send_header('Content-Type', CONTENT_TYPE_LATEST)
            self.end_headers()
            self.wfile.write(output)
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == '__main__':
    server = HTTPServer(('0.0.0.0', PORT), Handler)
    print("pm2 exporter listening on", PORT)
    server.serve_forever()
