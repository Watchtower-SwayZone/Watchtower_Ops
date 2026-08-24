from fastapi import FastAPI
import psutil
import datetime

app = FastAPI()

@app.get("/api/telemetry")
async def get_telemetry():
    return {
        "status": "ONLINE",
        "cpu_load": psutil.cpu_percent(),
        "memory_usage": psutil.virtual_memory().percent,
        "timestamp": datetime.datetime.now().isoformat()
    }
