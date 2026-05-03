from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.core.supabase import sb_insert, sb_select, sb_update
from app.core.auth import require_auth
import uuid

control_router = APIRouter(tags=["Controls"])
_store: dict = {}

class Control(BaseModel):
    name: str
    description: str = ""
    framework: str = "SOC2"
    control_id: str = ""
    category: str = "General"
    status: str = "not_implemented"
    owner: str = ""
    linked_risks: List[str] = []

class Evidence(BaseModel):
    control_id: str
    title: str
    description: str = ""
    evidence_type: str = "screenshot"

@control_router.post("/")
async def create_control(control: Control, user: dict = Depends(require_auth)):
    ctrl_id = str(uuid.uuid4())
    record = {
        "id": ctrl_id, "user_id": user["id"],
        "created_at": datetime.now().isoformat(), **control.dict()
    }
    persisted = sb_insert("controls", record)
    if not persisted:
        _store[ctrl_id] = record
    return record

@control_router.get("/")
async def list_controls(framework: Optional[str] = None, status: Optional[str] = None, user: dict = Depends(require_auth)):
    rows = sb_select("controls", {"user_id": user["id"]})
    items = rows if rows else list(_store.values())
    if framework: items = [c for c in items if c.get("framework") == framework]
    if status: items = [c for c in items if c.get("status") == status]
    by_status: dict = {}
    for c in items:
        s = c.get("status", "not_implemented")
        by_status[s] = by_status.get(s, 0) + 1
    return {"controls": items, "total": len(items), "by_status": by_status}

@control_router.put("/{control_id}/status")
async def update_status(control_id: str, status: str, notes: str = "", user: dict = Depends(require_auth)):
    patch = {"status": status, "notes": notes, "updated_at": datetime.now().isoformat()}
    updated = sb_update("controls", control_id, patch)
    if updated: return updated
    if control_id in _store:
        _store[control_id].update(patch); return _store[control_id]
    return {"error": "Control not found"}

@control_router.post("/{control_id}/evidence")
async def add_evidence(control_id: str, evidence: Evidence, user: dict = Depends(require_auth)):
    ev_id = str(uuid.uuid4())
    record = {"id": ev_id, "user_id": user["id"], "created_at": datetime.now().isoformat(), **evidence.dict()}
    sb_insert("evidence", record)
    return record

@control_router.get("/frameworks")
async def list_frameworks():
    return {"frameworks": ["SOC2","GDPR","ISO27001","HIPAA","PCI-DSS","NIST"]}
