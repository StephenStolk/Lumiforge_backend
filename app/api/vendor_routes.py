from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timedelta
from app.core.supabase import sb_insert, sb_select, sb_update
from app.core.auth import require_auth
import uuid

vendor_router = APIRouter(tags=["Vendor Management"])
_store: dict = {}

class Vendor(BaseModel):
    name: str
    category: str = "saas"
    risk_tier: str = "medium"
    data_access: List[str] = []
    contact_email: str = ""
    review_frequency_days: int = 365

@vendor_router.post("/")
async def add_vendor(vendor: Vendor, user: dict = Depends(require_auth)):
    vendor_id = str(uuid.uuid4())
    record = {
        "id": vendor_id, "user_id": user["id"],
        "created_at": datetime.now().isoformat(), "status": "active",
        "next_review_date": (datetime.now() + timedelta(days=vendor.review_frequency_days)).isoformat(),
        **vendor.dict()
    }
    persisted = sb_insert("vendors", record)
    if not persisted:
        _store[vendor_id] = record
    return record

@vendor_router.get("/")
async def list_vendors(user: dict = Depends(require_auth)):
    rows = sb_select("vendors", {"user_id": user["id"]})
    return {"vendors": rows if rows else list(_store.values())}

@vendor_router.put("/{vendor_id}")
async def update_vendor(vendor_id: str, data: dict, user: dict = Depends(require_auth)):
    updated = sb_update("vendors", vendor_id, data)
    if updated: return updated
    if vendor_id in _store:
        _store[vendor_id].update(data); return _store[vendor_id]
    return {"error": "Vendor not found"}
