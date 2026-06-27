"""
Lumiforge MCP Routes — AI Agent endpoints.
All agent calls are persisted to Supabase for history/analytics.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from backend.app.core.config import settings
from backend.app.core.supabase import sb_insert
from backend.app.core.auth import require_auth
from backend.app.agents.compliance_agent import (
    run_smart_control_suggestions, run_ai_auditor,
    run_natural_language_query, run_gap_detection
)
import uuid

mcp_router = APIRouter(tags=["AI Agent / MCP"])

class SmartSuggestionRequest(BaseModel):
    tech_stack: List[str]
    target_frameworks: List[str]
    current_state: str

class AuditorRequest(BaseModel):
    context: str
    user_answers: Optional[List[dict]] = None

class NLQRequest(BaseModel):
    question: str
    org_context: dict = {}

class GapDetectionRequest(BaseModel):
    controls: List[dict]
    framework: str


def _persist_agent_run(user_id: str, agent: str, input_data: dict, result: dict):
    """Save every agent invocation to Supabase for history + analytics."""
    sb_insert("agent_runs", {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "agent": agent,
        "input": input_data,
        "output": result,
        "model_used": settings.llm_model,
        "created_at": datetime.now().isoformat(),
    })


@mcp_router.post("/suggest-controls")
async def suggest_controls(request: SmartSuggestionRequest, user: dict = Depends(require_auth)):
    result = run_smart_control_suggestions(request.tech_stack, request.target_frameworks, request.current_state)
    _persist_agent_run(user["id"], "smart_control_advisor", request.dict(), result)
    return {"agent": "SmartControlAdvisor", "model": settings.llm_model, "rag_enabled": True, **result}


@mcp_router.post("/ai-auditor")
async def ai_auditor(request: AuditorRequest, user: dict = Depends(require_auth)):
    result = run_ai_auditor(request.context, request.user_answers)
    _persist_agent_run(user["id"], "ai_auditor", request.dict(), result)
    return {"agent": "AIAuditor", "mode": "simulation", **result}


@mcp_router.post("/query")
async def natural_language_query(request: NLQRequest, user: dict = Depends(require_auth)):
    result = run_natural_language_query(request.question, request.org_context)
    _persist_agent_run(user["id"], "compliance_assistant", request.dict(), result)
    return {"agent": "ComplianceAssistant", "question": request.question, **result}


@mcp_router.post("/gap-detection")
async def gap_detection(request: GapDetectionRequest, user: dict = Depends(require_auth)):
    result = run_gap_detection(request.controls, request.framework)
    _persist_agent_run(user["id"], "gap_detector", request.dict(), result)
    return {"agent": "GapDetector", "framework": request.framework, **result}


@mcp_router.get("/agents")
async def list_agents():
    return {"agents": [
        {"id": "compliance_analyzer", "name": "Compliance Analyzer", "description": "Deep document compliance analysis with RAG + blockchain proof", "endpoint": "/api/analyze", "capabilities": ["document_analysis", "rag", "blockchain_proof"]},
        {"id": "smart_control_advisor", "name": "Smart Control Advisor", "description": "AI control suggestions based on your tech stack", "endpoint": "/api/mcp/suggest-controls", "capabilities": ["control_mapping", "tool_recommendations"]},
        {"id": "ai_auditor", "name": "AI Auditor", "description": "Simulate real compliance audits with AI persona", "endpoint": "/api/mcp/ai-auditor", "capabilities": ["audit_simulation", "response_evaluation"]},
        {"id": "compliance_assistant", "name": "Compliance Assistant", "description": "Ask compliance questions in plain English", "endpoint": "/api/mcp/query", "capabilities": ["natural_language", "plain_english_answers"]},
        {"id": "gap_detector", "name": "Gap Detector", "description": "Find missing controls and high-risk areas", "endpoint": "/api/mcp/gap-detection", "capabilities": ["gap_analysis", "risk_identification"]},
    ]}


@mcp_router.get("/history")
async def agent_history(user: dict = Depends(require_auth)):
    """Return past agent runs for this user."""
    from backend.app.core.supabase import sb_select
    rows = sb_select("agent_runs", {"user_id": user["id"]}, limit=50)
    return {"runs": rows, "total": len(rows)}
