from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.core.supabase import sb_insert, sb_select, sb_update
from app.core.auth import require_auth
import uuid

risk_router = APIRouter(tags=["Risk Management"])
_store: dict = {}  # in-memory fallback

class Risk(BaseModel):
    title: str
    description: str = ""
    category: str = "Technical"
    likelihood: int = 3
    impact: int = 3
    owner: str = ""
    frameworks: List[str] = []
    linked_controls: List[str] = []

@risk_router.post("/")
async def create_risk(risk: Risk, user: dict = Depends(require_auth)):
    risk_id = str(uuid.uuid4())
    score = risk.likelihood * risk.impact
    severity = "CRITICAL" if score >= 20 else "HIGH" if score >= 12 else "MEDIUM" if score >= 6 else "LOW"
    record = {
        "id": risk_id, "user_id": user["id"],
        "created_at": datetime.now().isoformat(),
        "status": "open", "risk_score": score, "severity": severity,
        **risk.dict()
    }
    persisted = sb_insert("risks", record)
    if not persisted:
        _store[risk_id] = record
    return record

@risk_router.get("/")
async def list_risks(status: Optional[str] = None, user: dict = Depends(require_auth)):
    rows = sb_select("risks", {"user_id": user["id"]})
    items = rows if rows else list(_store.values())
    if status:
        items = [r for r in items if r.get("status") == status]
    by_sev = {}
    for r in items:
        s = r.get("severity", "MEDIUM")
        by_sev[s] = by_sev.get(s, 0) + 1
    return {"risks": items, "total": len(items), "by_severity": by_sev}

@risk_router.put("/{risk_id}")
async def update_risk(risk_id: str, data: dict, user: dict = Depends(require_auth)):
    updated = sb_update("risks", risk_id, data)
    if updated:
        return updated
    if risk_id in _store:
        _store[risk_id].update(data)
        return _store[risk_id]
    return {"error": "Risk not found"}

@risk_router.get("/heatmap")
async def risk_heatmap(user: dict = Depends(require_auth)):
    rows = sb_select("risks", {"user_id": user["id"]})
    items = rows if rows else list(_store.values())
    matrix = [[0]*5 for _ in range(5)]
    for r in items:
        l = min(int(r.get("likelihood", 3)), 5) - 1
        i = min(int(r.get("impact", 3)), 5) - 1
        matrix[l][i] += 1
    return {"matrix": matrix, "risks": items}
