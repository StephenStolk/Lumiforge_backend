from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.core.supabase import sb_insert, sb_select, sb_update
from app.core.auth import require_auth
import uuid

incident_router = APIRouter(tags=["Incident Management"])
_store: dict = {}

class Incident(BaseModel):
    title: str
    description: str = ""
    severity: str = "P3"
    category: str = "other"
    affected_systems: List[str] = []
    reported_by: str = ""
    frameworks_impacted: List[str] = []

class IncidentUpdate(BaseModel):
    status: Optional[str] = None
    response_actions: Optional[List[str]] = None
    notes: Optional[str] = None
    assignee: Optional[str] = None

@incident_router.post("/")
async def log_incident(incident: Incident, user: dict = Depends(require_auth)):
    incident_id = str(uuid.uuid4())
    severity_map = {"P1": "CRITICAL", "P2": "HIGH", "P3": "MEDIUM", "P4": "LOW"}
    record = {
        "id": incident_id, "user_id": user["id"],
        "created_at": datetime.now().isoformat(),
        "status": "open",
        "severity_label": severity_map.get(incident.severity, "MEDIUM"),
        "response_actions": [],
        "timeline": [{"event": "Incident logged", "timestamp": datetime.now().isoformat()}],
        **incident.dict()
    }
    persisted = sb_insert("incidents", record)
    if not persisted:
        _store[incident_id] = record
    return record

@incident_router.get("/")
async def list_incidents(status: Optional[str] = None, user: dict = Depends(require_auth)):
    rows = sb_select("incidents", {"user_id": user["id"]})
    items = rows if rows else list(_store.values())
    if status:
        items = [i for i in items if i.get("status") == status]
    return {"incidents": items, "total": len(items)}

@incident_router.put("/{incident_id}")
async def update_incident(incident_id: str, update: IncidentUpdate, user: dict = Depends(require_auth)):
    patch = {k: v for k, v in update.dict().items() if v is not None}
    updated = sb_update("incidents", incident_id, patch)
    if updated:
        return updated
    if incident_id in _store:
        _store[incident_id].update(patch)
        return _store[incident_id]
    return {"error": "Incident not found"}

@incident_router.get("/metrics")
async def incident_metrics(user: dict = Depends(require_auth)):
    rows = sb_select("incidents", {"user_id": user["id"]})
    items = rows if rows else list(_store.values())
    return {
        "total": len(items),
        "open": len([i for i in items if i.get("status") == "open"]),
        "resolved": len([i for i in items if i.get("status") == "resolved"]),
        "by_severity": {s: len([i for i in items if i.get("severity") == s]) for s in ["P1","P2","P3","P4"]}
    }
