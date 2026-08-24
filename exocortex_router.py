# [ENVIRONMENT: Host OS (OptiPlex) / Python Virtual Environment (.venv)]
# FILE: exocortex_router.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from exocortex_schemas import TaskRecord, TaskPriority, TaskStatus, AgentType
import uuid
from datetime import datetime, timezone

app = FastAPI(title="SwayZone Exocortex Core")

# Bypasses local network blocks so the C2 HUD on the monitor can read the data
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. SOVEREIGNTY CONTROL SURFACE
@app.get("/exocortex/control/state")
async def get_state():
    return {
        "mode": "private_ops",
        "agents": {"llm": "enabled", "osint": "disabled", "ops": "enabled"},
        "kill_switch": "armed"
    }

# 2. TASK INGRESS ROUTER
@app.post("/exocortex/tasks", response_model=TaskRecord)
async def create_task(intent: str, source: str = "human"):
    # Generates a fresh ledger entry based on Notebook's architecture
    return TaskRecord(
        id=str(uuid.uuid4()),
        source=source,
        agent=AgentType.null,
        intent=intent,
        payload={"diagnostic": "Pipeline verified. Ready for payload."},
        priority=TaskPriority.normal,
        status=TaskStatus.queued,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc)
    )