# [ENVIRONMENT: Host OS (OptiPlex) / Python Virtual Environment (.venv)]
# FILE: exocortex_schemas.py

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum

class AgentType(str, Enum):
    llm = "llm"
    osint = "osint"
    ops = "ops"
    bridge = "bridge"
    null = "null"

class TaskPriority(str, Enum):
    low = "low"
    normal = "normal"
    high = "high"

class TaskStatus(str, Enum):
    queued = "queued"
    assigned = "assigned"
    running = "running"
    completed = "completed"
    failed = "failed"
    paused = "paused"

class TaskRecord(BaseModel):
    id: str
    source: str = Field(description="human|agent|system")
    agent: AgentType
    intent: str
    payload: Dict[str, Any]
    priority: TaskPriority
    status: TaskStatus
    created_at: datetime
    updated_at: datetime

class EventRecord(BaseModel):
    id: str
    task_id: str
    type: str
    agent: AgentType
    timestamp: datetime
    data: Dict[str, Any]

class ArtifactRecord(BaseModel):
    id: str
    task_id: str
    kind: str = Field(description="text|file|link|log")
    label: str
    location: str
    created_at: datetime