
# vendor_router = APIRouter(tags=["Vendor Management"])
# _store: dict = {}

from fastapi import APIRouter, Depends
from datetime import datetime, timedelta
from app.core.deps import get_current_user
from app.core.schema import VendorCreate, VendorUpdate
from app.services.crud_service import create_record, list_records, get_record, update_record, delete_record

router = APIRouter()

@router.post("/vendors")
async def create_vendor(vendor: VendorCreate, current_user: dict = Depends(get_current_user)):
    data = vendor.model_dump()
    data["next_review_date"] = (datetime.utcnow() + timedelta(days=vendor.review_frequency_days)).isoformat()
    return create_record("vendors", current_user["id"], data)

@router.get("/vendors")
async def get_vendors(current_user: dict = Depends(get_current_user)):
    return list_records("vendors", current_user["id"])

@router.get("/vendors/{vendor_id}")
async def get_vendor(vendor_id: str, current_user: dict = Depends(get_current_user)):
    return get_record("vendors", current_user["id"], vendor_id)

@router.patch("/vendors/{vendor_id}")
async def update_vendor(vendor_id: str, vendor: VendorUpdate, current_user: dict = Depends(get_current_user)):
    data = vendor.model_dump(exclude_unset=True)
    return update_record("vendors", current_user["id"], vendor_id, data)

@router.delete("/vendors/{vendor_id}")
async def delete_vendor(vendor_id: str, current_user: dict = Depends(get_current_user)):
    delete_record("vendors", current_user["id"], vendor_id)
    return {"message": "Vendor deleted"}

# ── AI Agent endpoint ────────────────────────────────────────────────────────
from pydantic import BaseModel as _BM
from app.agents.compliance_agent import run_natural_language_query as _nlq
from app.core.supabase import sb_insert as _ins
import uuid as _uuid
from datetime import datetime as _dt

class VendorAIRequest(_BM):
    vendor_id: str
    action: str   # "risk_assessment" | "questionnaire" | "due_diligence"

@router.post("/vendors/{vendor_id}/ai-assess")
async def ai_vendor_assessment(vendor_id: str, current_user: dict = Depends(get_current_user)):
    """Run AI risk assessment on a specific vendor using stored vendor data."""
    from app.core.supabase import get_supabase
    db = get_supabase()
    vendor = None
    if db:
        res = db.table("vendors").select("*").eq("id", vendor_id).execute()
        vendor = res.data[0] if res.data else None

    if not vendor:
        from fastapi import HTTPException
        raise HTTPException(404, "Vendor not found")

    question = (
        f"Perform a third-party risk assessment for this vendor:\n"
        f"Name: {vendor.get('name')}, Category: {vendor.get('category')}, "
        f"Risk Tier: {vendor.get('risk_tier')}, Data Access: {vendor.get('data_access')}, "
        f"Status: {vendor.get('status')}.\n"
        f"Assess: 1) Data privacy risks 2) Operational dependency 3) Compliance gaps "
        f"4) Recommended due-diligence actions 5) Overall risk score 0-100."
    )
    result = _nlq(question, {"vendor": vendor})
    result["vendor_id"] = vendor_id
    result["vendor_name"] = vendor.get("name")

    _ins("agent_runs", {
        "id": str(_uuid.uuid4()), "user_id": current_user["id"],
        "agent": "vendor_risk_assessor",
        "input": {"vendor_id": vendor_id, "vendor_name": vendor.get("name")},
        "output": result, "model_used": "openrouter",
        "created_at": _dt.now().isoformat(),
    })
    return result


@router.post("/vendors/{vendor_id}/questionnaire")
async def generate_vendor_questionnaire(vendor_id: str, current_user: dict = Depends(get_current_user)):
    """Generate a security questionnaire for a vendor using AI."""
    from app.core.supabase import get_supabase
    db = get_supabase()
    vendor = None
    if db:
        res = db.table("vendors").select("*").eq("id", vendor_id).execute()
        vendor = res.data[0] if res.data else None

    category = vendor.get("category", "SaaS") if vendor else "SaaS"
    question = (
        f"Generate a security questionnaire for a {category} vendor. "
        f"Include 8-10 questions covering: access controls, data encryption, "
        f"incident response, business continuity, sub-processors, certifications. "
        f"Format as JSON with fields: question, category, required (bool), risk_weight (1-5)."
    )
    result = _nlq(question, {})
    return {"vendor_id": vendor_id, "questionnaire": result}
