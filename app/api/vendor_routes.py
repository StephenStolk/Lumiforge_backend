
# vendor_router = APIRouter(tags=["Vendor Management"])
# _store: dict = {}

from fastapi import APIRouter, Depends
from datetime import datetime, timedelta
from backend.app.core.deps import get_current_user
from backend.app.core.schema import VendorCreate, VendorUpdate
from backend.app.services.crud_service import create_record, list_records, get_record, update_record, delete_record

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