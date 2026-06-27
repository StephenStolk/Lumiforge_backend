
# risk_router = APIRouter(tags=["Risk Management"])
# _store: dict = {}  # in-memory fallback

from fastapi import APIRouter, Depends, Query
from typing import Optional
from backend.app.core.deps import get_current_user
from backend.app.core.schema import RiskCreate, RiskUpdate
from backend.app.services.crud_service import create_record, list_records, get_record, update_record, delete_record

router = APIRouter()

SEVERITY_BANDS = [
    (1, 4, "LOW"),
    (5, 9, "MEDIUM"),
    (10, 16, "HIGH"),
    (17, 25, "CRITICAL"),
]

def calculate_severity(score: int) -> str:
    for low, high, label in SEVERITY_BANDS:
        if low <= score <= high:
            return label
    return "LOW"

@router.post("/risks")
async def create_risk(risk: RiskCreate, current_user: dict = Depends(get_current_user)):
    risk_score = risk.likelihood * risk.impact
    severity = calculate_severity(risk_score)
    data = risk.model_dump()
    data["risk_score"] = risk_score
    data["severity"] = severity
    return create_record("risks", current_user["id"], data)

@router.get("/risks")
async def get_risks(
    status: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    filters = {"status": status} if status else {}
    return list_records("risks", current_user["id"], extra_filters=filters)

@router.get("/risks/{risk_id}")
async def get_risk(risk_id: str, current_user: dict = Depends(get_current_user)):
    return get_record("risks", current_user["id"], risk_id)

@router.patch("/risks/{risk_id}")
async def update_risk(risk_id: str, risk: RiskUpdate, current_user: dict = Depends(get_current_user)):
    data = risk.model_dump(exclude_unset=True)
    if "likelihood" in data or "impact" in data:
        existing = get_record("risks", current_user["id"], risk_id)
        likelihood = data.get("likelihood", existing["likelihood"])
        impact = data.get("impact", existing["impact"])
        data["risk_score"] = likelihood * impact
        data["severity"] = calculate_severity(data["risk_score"])
    return update_record("risks", current_user["id"], risk_id, data)

@router.delete("/risks/{risk_id}")
async def delete_risk(risk_id: str, current_user: dict = Depends(get_current_user)):
    delete_record("risks", current_user["id"], risk_id)
    return {"message": "Risk deleted"}