from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.core.supabase import sb_insert, sb_select, sb_update
from app.core.auth import require_auth
import uuid

employee_router = APIRouter(tags=["Employees"])
_store: dict = {}

ONBOARDING_TASKS = [
    {"task": "Sign NDA", "category": "legal"},
    {"task": "Complete security training", "category": "training"},
    {"task": "Enable MFA on all accounts", "category": "security"},
    {"task": "Review acceptable use policy", "category": "policy"},
    {"task": "Setup hardware encryption", "category": "security"},
    {"task": "Background check completed", "category": "hr"},
    {"task": "Access provisioning review", "category": "access"},
]

class Employee(BaseModel):
    name: str
    email: str
    department: str = ""
    role: str = ""
    manager: str = ""
    start_date: str = ""

@employee_router.post("/")
async def create_employee(emp: Employee, user: dict = Depends(require_auth)):
    emp_id = str(uuid.uuid4())
    tasks = [{"id": str(uuid.uuid4()), **t, "completed": False} for t in ONBOARDING_TASKS]
    record = {
        "id": emp_id, "user_id": user["id"],
        "created_at": datetime.now().isoformat(),
        "onboarding_tasks": tasks, "onboarding_complete": False,
        **emp.dict()
    }
    persisted = sb_insert("employees", record)
    if not persisted:
        _store[emp_id] = record
    return record

@employee_router.get("/")
async def list_employees(user: dict = Depends(require_auth)):
    rows = sb_select("employees", {"user_id": user["id"]})
    return {"employees": rows if rows else list(_store.values())}

@employee_router.put("/{employee_id}")
async def update_employee(employee_id: str, data: dict, user: dict = Depends(require_auth)):
    updated = sb_update("employees", employee_id, data)
    if updated: return updated
    if employee_id in _store:
        _store[employee_id].update(data); return _store[employee_id]
    return {"error": "Employee not found"}
