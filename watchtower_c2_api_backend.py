# [Environment: Host OS (OptiPlex) - Python Virtual Environment]

import asyncio
import ipaddress
import os
import subprocess
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Watchtower C2 Execution API")

# Configure CORS - restrict to explicit trusted origins via env var (comma-separated),
# defaulting to common local dev hosts instead of a wildcard.
_default_origins = "http://localhost:3000,http://localhost:5173,http://192.168.68.110:3000,http://192.168.68.110:5173"
allowed_origins = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", _default_origins).split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Authorized subnet for diagnostic actions. Configurable via env var.
AUTHORIZED_SUBNET = ipaddress.ip_network(os.environ.get("AUTHORIZED_SUBNET", "192.168.68.0/24"))


def is_authorized_ip(ip_address: str) -> bool:
    """Strictly validate the IP format and confirm it falls within the authorized subnet."""
    try:
        return ipaddress.ip_address(ip_address) in AUTHORIZED_SUBNET
    except ValueError:
        return False

class TargetPayload(BaseModel):
    target: str

class NmapPayload(BaseModel):
    ip_address: str

@app.get("/api/status")
async def get_status():
    """Health check for the C2 API."""
    return {"status": "nominal", "environment": "OptiPlex Host (192.168.68.110)"}

@app.post("/api/execute/mesh-sync")
async def execute_mesh_sync():
    """Triggers the local mesh baseline synchronization script."""
    try:
        # Utilize asyncio.create_subprocess_exec for non-blocking execution
        process = await asyncio.create_subprocess_exec(
            "python", "mesh_sync_skill.py",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        
        if process.returncode != 0:
             raise HTTPException(status_code=500, detail=f"Execution failed: {stderr.decode()}")
             
        return {"output": stdout.decode().strip(), "status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/execute/nmap")
async def execute_nmap(payload: NmapPayload):
    """Triggers an active perimeter scan against a specific mesh node."""
    # SECURITY BINDING: Strictly validate IP format and subnet membership
    if not is_authorized_ip(payload.ip_address):
        raise HTTPException(status_code=403, detail="[!] ERROR: Target IP invalid or outside authorized subnet boundary.")
        
    try:
        process = await asyncio.create_subprocess_exec(
            "nmap", "-sV", "-T4", "-F", payload.ip_address,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        return {"output": stdout.decode().strip(), "status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class TelemetryPayload(BaseModel):
    timestamp: str
    module: str
    event: str
    status: str
    anomalies_detected: int
    compliance_score: float

@app.post("/telemetry/sync")
async def sync_telemetry(payload: TelemetryPayload):
    """Receives and logs synthetic telemetry from the mesh."""
    # In a real environment, this would ingest into InfluxDB or a logging pipeline.
    print(f"[+] Telemetry Received from {payload.module} at {payload.timestamp}")
    print(f"    Event: {payload.event} | Status: {payload.status}")
    print(f"    Anomalies: {payload.anomalies_detected} | Compliance: {payload.compliance_score}")
    return {"status": "success", "message": "Telemetry ingested successfully."}

if __name__ == "__main__":
    import uvicorn
    # Bind to 0.00.0.0 to allow the Docker container shell to reach the host API
    print("[*] Initializing Watchtower C2 Backend API on 0.0.0.0:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
