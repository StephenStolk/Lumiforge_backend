
# employee_router = APIRouter(tags=["Employees"])
# _store: dict = {}

from fastapi import APIRouter, Depends
from app.core.deps import get_current_user
from app.core.schema import EmployeeCreate, EmployeeUpdate
from app.services.crud_service import create_record, list_records, get_record, update_record, delete_record

router = APIRouter()

@router.post("/employees")
async def create_employee(employee: EmployeeCreate, current_user: dict = Depends(get_current_user)):
    return create_record("employees", current_user["id"], employee.model_dump())

@router.get("/employees")
async def get_employees(current_user: dict = Depends(get_current_user)):
    return list_records("employees", current_user["id"])

@router.get("/employees/{employee_id}")
async def get_employee(employee_id: str, current_user: dict = Depends(get_current_user)):
    return get_record("employees", current_user["id"], employee_id)

@router.patch("/employees/{employee_id}")
async def update_employee(employee_id: str, employee: EmployeeUpdate, current_user: dict = Depends(get_current_user)):
    data = employee.model_dump(exclude_unset=True)
    return update_record("employees", current_user["id"], employee_id, data)

@router.delete("/employees/{employee_id}")
async def delete_employee(employee_id: str, current_user: dict = Depends(get_current_user)):
    delete_record("employees", current_user["id"], employee_id)
    return {"message": "Employee deleted"}

# ── AI Agent endpoints ───────────────────────────────────────────────────────
from app.agents.compliance_agent import run_natural_language_query as _nlq
from app.core.supabase import sb_insert as _ins
import uuid as _uuid
from datetime import datetime as _dt
from pydantic import BaseModel as _BM
from typing import List as _List

class TrainingPlanRequest(_BM):
    role: str
    department: str
    frameworks: _List[str] = ["SOC2", "GDPR"]

@router.post("/employees/ai-training-plan")
async def ai_training_plan(request: TrainingPlanRequest, current_user: dict = Depends(get_current_user)):
    """Generate a role-specific compliance training plan using AI."""
    question = (
        f"Create a compliance training plan for a {request.role} in {request.department}. "
        f"Frameworks: {', '.join(request.frameworks)}. "
        f"Include: required modules, estimated hours, priority order, assessment criteria. "
        f"Return as structured JSON with fields: module_name, duration_hours, priority, framework, description."
    )
    result = _nlq(question, {})
    _ins("agent_runs", {
        "id": str(_uuid.uuid4()), "user_id": current_user["id"],
        "agent": "training_planner",
        "input": request.dict(),
        "output": result, "model_used": "openrouter",
        "created_at": _dt.now().isoformat(),
    })
    return {"role": request.role, "training_plan": result}


@router.post("/employees/{employee_id}/ai-onboarding")
async def ai_onboarding_checklist(employee_id: str, current_user: dict = Depends(get_current_user)):
    """Generate a compliance onboarding checklist for a specific employee."""
    from app.core.supabase import get_supabase
    db = get_supabase()
    employee = None
    if db:
        res = db.table("employees").select("*").eq("id", employee_id).execute()
        employee = res.data[0] if res.data else None
    if not employee:
        from fastapi import HTTPException
        raise HTTPException(404, "Employee not found")

    question = (
        f"Generate a compliance onboarding checklist for: "
        f"Name: {employee.get('name')}, Role: {employee.get('role')}, "
        f"Department: {employee.get('department')}. "
        f"Include: policy acknowledgments, training modules, access provisioning, "
        f"security setup, compliance certifications needed. "
        f"Format as JSON list with: task, category, due_days_from_start, required."
    )
    result = _nlq(question, {"employee": employee})
    return {"employee_id": employee_id, "checklist": result}
