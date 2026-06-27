
# employee_router = APIRouter(tags=["Employees"])
# _store: dict = {}

from fastapi import APIRouter, Depends
from backend.app.core.deps import get_current_user
from backend.app.core.schema import EmployeeCreate, EmployeeUpdate
from backend.app.services.crud_service import create_record, list_records, get_record, update_record, delete_record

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