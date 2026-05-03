from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta
from app.core.supabase import sb_insert, sb_select, sb_update
from app.core.auth import require_auth
import uuid

policy_router = APIRouter(tags=["Policy Management"])
_store: dict = {}

class Policy(BaseModel):
    title: str
    category: str = "security"
    content: str = ""
    version: str = "1.0"
    frameworks: List[str] = []
    review_frequency_days: int = 365
    requires_acknowledgment: bool = True
    approvers: List[str] = []

@policy_router.post("/")
async def create_policy(policy: Policy, user: dict = Depends(require_auth)):
    policy_id = str(uuid.uuid4())
    record = {
        "id": policy_id, "user_id": user["id"],
        "created_at": datetime.now().isoformat(),
        "status": "draft", "approval_status": "pending",
        "next_review_date": (datetime.now() + timedelta(days=policy.review_frequency_days)).isoformat(),
        **policy.dict()
    }
    persisted = sb_insert("policies", record)
    if not persisted:
        _store[policy_id] = record
    return record

@policy_router.get("/")
async def list_policies(user: dict = Depends(require_auth)):
    rows = sb_select("policies", {"user_id": user["id"]})
    return {"policies": rows if rows else list(_store.values())}

@policy_router.put("/{policy_id}")
async def update_policy(policy_id: str, data: dict, user: dict = Depends(require_auth)):
    updated = sb_update("policies", policy_id, data)
    if updated: return updated
    if policy_id in _store:
        _store[policy_id].update(data); return _store[policy_id]
    return {"error": "Policy not found"}
