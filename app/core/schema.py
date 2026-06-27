from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# ---- Risks ----
class RiskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    category: Optional[str] = None
    likelihood: int = 3
    impact: int = 3
    owner: Optional[str] = None
    frameworks: List[str] = []
    linked_controls: List[str] = []


class RiskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    likelihood: Optional[int] = None
    impact: Optional[int] = None
    status: Optional[str] = None
    owner: Optional[str] = None
    frameworks: Optional[List[str]] = None
    linked_controls: Optional[List[str]] = None


# ---- Incidents ----
class IncidentCreate(BaseModel):
    title: str
    description: Optional[str] = None
    severity: str = "P3"
    category: Optional[str] = None
    affected_systems: List[str] = []
    reported_by: Optional[str] = None
    frameworks_impacted: List[str] = []


class IncidentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[str] = None
    status: Optional[str] = None
    response_actions: Optional[List[str]] = None
    timeline: Optional[List[dict]] = None


# ---- Controls ----
class ControlCreate(BaseModel):
    name: str
    description: Optional[str] = None
    framework: str = "SOC2"
    control_id: Optional[str] = None
    category: Optional[str] = None
    owner: Optional[str] = None
    notes: Optional[str] = None
    linked_risks: List[str] = []


class ControlUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    owner: Optional[str] = None
    notes: Optional[str] = None
    linked_risks: Optional[List[str]] = None


# ---- Evidence ----
class EvidenceCreate(BaseModel):
    control_id: str
    title: str
    description: Optional[str] = None
    evidence_type: Optional[str] = None


# ---- Vendors ----
class VendorCreate(BaseModel):
    name: str
    category: Optional[str] = None
    risk_tier: Optional[str] = None
    data_access: List[str] = []
    contact_email: Optional[str] = None
    review_frequency_days: int = 365


class VendorUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    risk_tier: Optional[str] = None
    data_access: Optional[List[str]] = None
    contact_email: Optional[str] = None
    status: Optional[str] = None


# ---- Employees ----
class EmployeeCreate(BaseModel):
    name: str
    email: str
    department: Optional[str] = None
    role: Optional[str] = None
    manager: Optional[str] = None
    start_date: Optional[str] = None
    onboarding_tasks: List[str] = []


class EmployeeUpdate(BaseModel):
    department: Optional[str] = None
    role: Optional[str] = None
    manager: Optional[str] = None
    onboarding_tasks: Optional[List[str]] = None
    onboarding_complete: Optional[bool] = None


# ---- Policies ----
class PolicyCreate(BaseModel):
    title: str
    category: Optional[str] = None
    content: Optional[str] = None
    version: str = "1.0"
    frameworks: List[str] = []
    requires_acknowledgment: bool = True
    approvers: List[str] = []


class PolicyUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    version: Optional[str] = None
    status: Optional[str] = None
    approval_status: Optional[str] = None