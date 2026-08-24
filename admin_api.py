# [Environment: Python Virtual Environment]
import asyncio
import ipaddress
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(title="Watchtower Administrative API")

# PATCH: Explicit allowed origins to satisfy strict browser CORS requirements.
# Configurable via ALLOWED_ORIGINS env var (comma-separated).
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

class NodeDiagnosticRequest(BaseModel):
    ip_address: str

@app.get("/api/status")
async def get_status():
    """Health check for the Administrative API."""
    return {"status": "nominal", "environment": "Isolated Python Virtual Environment"}

@app.post("/api/execute/mesh-sync")
async def execute_mesh_sync():
    """Triggers the routine topology synchronization."""
    try:
        process = await asyncio.create_subprocess_exec(
            "python", "mesh_sync_skill.py",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        
        if process.returncode != 0:
             raise HTTPException(status_code=500, detail=f"Synchronization failed: {stderr.decode()}")
             
        return {"output": stdout.decode().strip(), "status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/execute/interrogate")
async def execute_interrogate(payload: NodeDiagnosticRequest):
    """Triggers a localized service diagnostic against a specific mesh node."""
    if not is_authorized_ip(payload.ip_address):
        raise HTTPException(status_code=403, detail="[!] ERROR: Target IP invalid or outside authorized subnet boundary.")
        
    try:
        process = await asyncio.create_subprocess_exec(
            "python", "mesh_interrogate.py", payload.ip_address,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        
        if process.returncode != 0:
             raise HTTPException(status_code=500, detail=f"Diagnostic failed: {stderr.decode()}")
             
        return {"output": stdout.decode().strip(), "status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    print("[*] Initializing Watchtower Administrative API on 0.0.0.0:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
