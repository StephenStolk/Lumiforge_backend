
# control_router = APIRouter(tags=["Controls"])
# _store: dict = {}

# @control_router.get("/frameworks")
# async def list_frameworks():
#     return {"frameworks": ["SOC2","GDPR","ISO27001","HIPAA","PCI-DSS","NIST"]}

from fastapi import APIRouter, Depends, Query
from typing import Optional
from datetime import datetime
from backend.app.core.deps import get_current_user
from backend.app.core.schema import ControlCreate, ControlUpdate, EvidenceCreate
from backend.app.services.crud_service import create_record, list_records, get_record, update_record, delete_record

router = APIRouter()

@router.post("/controls")
async def create_control(control: ControlCreate, current_user: dict = Depends(get_current_user)):
    data = control.model_dump()
    data["updated_at"] = datetime.utcnow().isoformat()
    return create_record("controls", current_user["id"], data)

@router.get("/controls")
async def get_controls(
    framework: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    filters = {}
    if framework:
        filters["framework"] = framework
    if status:
        filters["status"] = status
    return list_records("controls", current_user["id"], extra_filters=filters)

@router.get("/controls/{control_id}")
async def get_control(control_id: str, current_user: dict = Depends(get_current_user)):
    return get_record("controls", current_user["id"], control_id)

@router.patch("/controls/{control_id}")
async def update_control(control_id: str, control: ControlUpdate, current_user: dict = Depends(get_current_user)):
    data = control.model_dump(exclude_unset=True)
    data["updated_at"] = datetime.utcnow().isoformat()
    return update_record("controls", current_user["id"], control_id, data)

@router.delete("/controls/{control_id}")
async def delete_control(control_id: str, current_user: dict = Depends(get_current_user)):
    delete_record("controls", current_user["id"], control_id)
    return {"message": "Control deleted"}

# ---- Evidence (nested under controls) ----
@router.post("/controls/{control_id}/evidence")
async def add_evidence(control_id: str, evidence: EvidenceCreate, current_user: dict = Depends(get_current_user)):
    get_record("controls", current_user["id"], control_id)  # verify ownership
    data = evidence.model_dump()
    data["control_id"] = control_id
    return create_record("evidence", current_user["id"], data)

@router.get("/controls/{control_id}/evidence")
async def list_evidence(control_id: str, current_user: dict = Depends(get_current_user)):
    return list_records("evidence", current_user["id"], extra_filters={"control_id": control_id})