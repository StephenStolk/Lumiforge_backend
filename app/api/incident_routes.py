
# incident_router = APIRouter(tags=["Incident Management"])
# _store: dict = {}

from fastapi import APIRouter, Depends, Query
from typing import Optional
from datetime import datetime
from backend.app.core.deps import get_current_user
from backend.app.core.schema import IncidentCreate, IncidentUpdate
from backend.app.services.crud_service import create_record, list_records, get_record, update_record, delete_record

router = APIRouter()

SEVERITY_LABELS = {"P1": "Critical", "P2": "High", "P3": "Medium", "P4": "Low"}

@router.post("/incidents")
async def create_incident(incident: IncidentCreate, current_user: dict = Depends(get_current_user)):
    data = incident.model_dump()
    data["severity_label"] = SEVERITY_LABELS.get(incident.severity, "Medium")
    data["timeline"] = [{
        "event": "Incident reported",
        "timestamp": datetime.utcnow().isoformat()
    }]
    return create_record("incidents", current_user["id"], data)

@router.get("/incidents")
async def get_incidents(
    status: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user)
):
    filters = {}
    if status:
        filters["status"] = status
    if severity:
        filters["severity"] = severity
    return list_records("incidents", current_user["id"], extra_filters=filters)

@router.get("/incidents/{incident_id}")
async def get_incident(incident_id: str, current_user: dict = Depends(get_current_user)):
    return get_record("incidents", current_user["id"], incident_id)

@router.patch("/incidents/{incident_id}")
async def update_incident(incident_id: str, incident: IncidentUpdate, current_user: dict = Depends(get_current_user)):
    data = incident.model_dump(exclude_unset=True)

    if "status" in data:
        existing = get_record("incidents", current_user["id"], incident_id)
        timeline = existing.get("timeline", [])
        timeline.append({
            "event": f"Status changed to {data['status']}",
            "timestamp": datetime.utcnow().isoformat()
        })
        data["timeline"] = timeline

    return update_record("incidents", current_user["id"], incident_id, data)

@router.delete("/incidents/{incident_id}")
async def delete_incident(incident_id: str, current_user: dict = Depends(get_current_user)):
    delete_record("incidents", current_user["id"], incident_id)
    return {"message": "Incident deleted"}