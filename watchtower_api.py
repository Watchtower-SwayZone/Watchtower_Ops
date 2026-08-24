import os
import psutil
import datetime
import time
import subprocess
import json
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import pandas as pd
from influxdb_client import InfluxDBClient

load_dotenv()

app = FastAPI(title="Watchtower C2 API")

# Allow CORS for the React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Node IDs
S25_ID = "adb-R5CY53NEAAY-IYwX0h._adb-tls-connect._tcp"
TABA8_ID = "adb-R8YW40WRQLA-xrOfga._adb-tls-connect._tcp"

# Global state for network tracking
net_last_time = time.time()
net_io = psutil.net_io_counters()
net_last_sent = net_io.bytes_sent
net_last_recv = net_io.bytes_recv

@app.get("/api/c2/telemetry")
def get_telemetry():
    global net_last_time, net_last_sent, net_last_recv
    
    cpu_val = psutil.cpu_percent()
    ram_val = psutil.virtual_memory().percent
    disk_val = psutil.disk_usage('/').percent
    
    curr_time = time.time()
    net_io = psutil.net_io_counters()
    
    dt = curr_time - net_last_time
    if dt > 0:
        sent_speed = (net_io.bytes_sent - net_last_sent) / dt
        recv_speed = (net_io.bytes_recv - net_last_recv) / dt
    else:
        sent_speed = recv_speed = 0
        
    net_last_time = curr_time
    net_last_sent = net_io.bytes_sent
    net_last_recv = net_io.bytes_recv
    
    temps = "N/A"
    if hasattr(psutil, "sensors_temperatures"):
        try:
            t = psutil.sensors_temperatures()
            if t:
                first_sensor = list(t.values())[0]
                if first_sensor: temps = f"{first_sensor[0].current}°C"
        except:
            pass
            
    jobs = []
    for p in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            if p.info['name'] in ['python.exe', 'python3', 'python'] and p.info['cmdline']:
                cmd = " ".join(p.info['cmdline'])
                if 'Watchtower_Ops' in cmd or 'watchtower' in cmd:
                    jobs.append({"pid": p.info['pid'], "command": cmd})
        except:
            pass

    return {
        "cpu": cpu_val,
        "ram": ram_val,
        "disk": disk_val,
        "temps": temps,
        "network": {
            "sent_bps": sent_speed,
            "recv_bps": recv_speed
        },
        "jobs": jobs
    }

def hex_to_ip(hex_str):
    try:
        ip_hex, port_hex = hex_str.split(':')
        ip = ".".join(map(str, [int(ip_hex[i:i+2], 16) for i in range(6, -1, -2)]))
        port = int(port_hex, 16)
        return f"{ip}:{port}"
    except:
        return hex_str

@app.get("/api/c2/adb")
def get_adb_status():
    results = []
    cmd = f'adb -s {S25_ID} shell "cat /proc/net/tcp | grep 1F40"'
    try:
        output = subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT).decode()
        if output:
            lines = output.strip().split('\n')
            for line in lines:
                parts = line.split()
                if len(parts) > 3:
                    local = hex_to_ip(parts[1])
                    remote = hex_to_ip(parts[2])
                    state = parts[3]
                    
                    status = "UNKNOWN"
                    if state == "01": status = "ESTABLISHED"
                    elif state == "0A": status = "LISTEN"
                    
                    results.append({
                        "local": local,
                        "remote": remote,
                        "state": status
                    })
    except:
        pass
        
    return {"connections": results}

@app.get("/api/mcp/telemetry")
def get_mcp_telemetry():
    try:
        url = os.getenv("INFLUX_URL", "http://127.0.0.1:8086")
        token = os.getenv("INFLUX_TOKEN", "your-rotated-dashboard-token")
        org = os.getenv("INFLUX_ORG", "watchtower")
        
        client = InfluxDBClient(url=url, token=token, org=org, timeout=3000)
        query = '''
        from(bucket: "watchtower")
          |> range(start: -10m)
          |> filter(fn: (r) => r["_measurement"] == "mcp_server_telemetry")
          |> filter(fn: (r) => r["_field"] == "valid_json_frames" or r["_field"] == "diverted_log_lines")
          |> aggregateWindow(every: 10s, fn: sum, createEmpty: false)
        '''
        tables = client.query_api().query(query, org=org)
        
        data = []
        for table in tables:
            for record in table.records:
                data.append({
                    "time": record.get_time().isoformat(),
                    "server": record.values.get("server_name", "unknown"),
                    "metric": record.get_field(),
                    "value": record.get_value()
                })
                
        return {"data": data}
    except Exception as e:
        return {"error": str(e), "data": []}

@app.get("/api/c2/topology")
def get_topology():
    # Simulated static topology representation mimicking the compute_topology_figure from streamlit
    nodes = [
        {"id": "Gateway (.1)", "type": "Router", "services": "HTTP/S", "color": "#ff4b4b"},
        {"id": "OptiPlex (.110)", "type": "Server", "services": "SSH(VULN)/SMB(BLK)/HTTP", "color": "#faca2b"},
        {"id": "S25 Edge (.109)", "type": "Mobile", "services": "AWS Uplink (C2PA)", "color": "#00d4ff"},
        {"id": "Tab A8 (.112)", "type": "Mobile/Root", "services": "ADB", "color": "#00d4ff"},
        {"id": "M7 Monitor (.101)", "type": "Multimedia", "services": "Samsung/Cast (ONLINE)", "color": "#a29bfe"},
        {"id": "Node (.102)", "type": "Multimedia", "services": "Cast", "color": "#a29bfe"},
        {"id": "Xbox (.115)", "type": "Console", "services": "IIS/UPnP", "color": "#107c10"},
        {"id": "TPV Display (.100)", "type": "Display", "services": "None", "color": "#54a0ff"},
        {"id": "Ring 1 (.116)", "type": "Security", "services": "Surveillance", "color": "#ff9f43"}
    ]
    edges = [{"source": "Gateway (.1)", "target": n["id"]} for n in nodes if n["id"] != "Gateway (.1)"]
    return {"nodes": nodes, "edges": edges}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
