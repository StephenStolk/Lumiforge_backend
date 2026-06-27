
# policy_router = APIRouter(tags=["Policy Management"])
# _store: dict = {}

from fastapi import APIRouter, Depends
from backend.app.core.deps import get_current_user
from backend.app.core.schema import PolicyCreate, PolicyUpdate
from backend.app.services.crud_service import create_record, list_records, get_record, update_record, delete_record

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