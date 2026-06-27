
# policy_router = APIRouter(tags=["Policy Management"])
# _store: dict = {}

from fastapi import APIRouter, Depends
from app.core.deps import get_current_user
from app.core.schema import PolicyCreate, PolicyUpdate
from app.services.crud_service import create_record, list_records, get_record, update_record, delete_record

router = APIRouter()

@router.post("/policies")
async def create_policy(policy: PolicyCreate, current_user: dict = Depends(get_current_user)):
    return create_record("policies", current_user["id"], policy.model_dump())

@router.get("/policies")
async def get_policies(current_user: dict = Depends(get_current_user)):
    return list_records("policies", current_user["id"])

@router.get("/policies/{policy_id}")
async def get_policy(policy_id: str, current_user: dict = Depends(get_current_user)):
    return get_record("policies", current_user["id"], policy_id)

@router.patch("/policies/{policy_id}")
async def update_policy(policy_id: str, policy: PolicyUpdate, current_user: dict = Depends(get_current_user)):
    data = policy.model_dump(exclude_unset=True)
    return update_record("policies", current_user["id"], policy_id, data)

@router.delete("/policies/{policy_id}")
async def delete_policy(policy_id: str, current_user: dict = Depends(get_current_user)):
    delete_record("policies", current_user["id"], policy_id)
    return {"message": "Policy deleted"}

# ── AI Agent endpoints ───────────────────────────────────────────────────────
from app.agents.compliance_agent import run_natural_language_query as _nlq
from app.core.supabase import sb_insert as _ins
import uuid as _uuid
from datetime import datetime as _dt

@router.post("/policies/{policy_id}/ai-review")
async def ai_policy_review(policy_id: str, current_user: dict = Depends(get_current_user)):
    """AI reviews a policy for gaps, ambiguities, and framework alignment."""
    from app.core.supabase import get_supabase
    db = get_supabase()
    policy = None
    if db:
        res = db.table("policies").select("*").eq("id", policy_id).execute()
        policy = res.data[0] if res.data else None
    if not policy:
        from fastapi import HTTPException
        raise HTTPException(404, "Policy not found")

    question = (
        f"Review this compliance policy:\nTitle: {policy.get('title')}\n"
        f"Category: {policy.get('category')}\nFrameworks: {policy.get('frameworks')}\n"
        f"Content: {(policy.get('content') or '')[:2000]}\n\n"
        f"Provide: 1) Overall quality score 0-100 "
        f"2) Gaps or missing clauses 3) Framework alignment issues "
        f"4) Recommended improvements 5) Approval recommendation."
    )
    result = _nlq(question, {"policy": policy})
    result["policy_id"] = policy_id

    _ins("agent_runs", {
        "id": str(_uuid.uuid4()), "user_id": current_user["id"],
        "agent": "policy_reviewer",
        "input": {"policy_id": policy_id, "policy_title": policy.get("title")},
        "output": result, "model_used": "openrouter",
        "created_at": _dt.now().isoformat(),
    })
    return result


@router.post("/policies/ai-generate")
async def ai_generate_policy(request: dict, current_user: dict = Depends(get_current_user)):
    """Generate a draft policy using AI based on type and frameworks."""
    policy_type = request.get("policy_type", "Access Control")
    frameworks = request.get("frameworks", ["SOC2"])
    question = (
        f"Generate a professional {policy_type} policy for compliance with {', '.join(frameworks)}. "
        f"Include: Purpose, Scope, Policy Statement, Roles & Responsibilities, "
        f"Procedures, Enforcement, Review Schedule. Make it production-ready."
    )
    result = _nlq(question, {})
    return {"policy_type": policy_type, "frameworks": frameworks, "generated": result}
