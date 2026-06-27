"""
Lumiforge MCP Routes — AI Agent endpoints.
All agents optionally accept a document_id — when provided, they ground
their analysis in the actual uploaded document via RAG retrieval rather
than relying on free-text context alone.
"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.core.config import settings
from app.core.supabase import sb_insert, sb_select
from app.core.auth import require_auth
from app.agents.compliance_agent import (
    run_smart_control_suggestions, run_ai_auditor,
    run_natural_language_query, run_gap_detection
)
from app.rag.retriever import retrieve_relevant_chunks
import uuid

mcp_router = APIRouter(tags=["AI Agent / MCP"])


# ── Request schemas ──────────────────────────────────────────────────────────

class SmartSuggestionRequest(BaseModel):
    tech_stack: List[str]
    target_frameworks: List[str]
    current_state: str
    document_id: Optional[str] = None   # ← NEW: ground in uploaded doc

class AuditorRequest(BaseModel):
    context: str
    user_answers: Optional[List[dict]] = None
    document_id: Optional[str] = None   # ← NEW

class NLQRequest(BaseModel):
    question: str
    org_context: dict = {}
    document_id: Optional[str] = None   # ← NEW

class GapDetectionRequest(BaseModel):
    controls: List[dict]
    framework: str
    document_id: Optional[str] = None   # ← NEW


# ── RAG helper ───────────────────────────────────────────────────────────────

def _fetch_doc_context(document_id: Optional[str], query: str) -> str:
    """If a document_id is provided, retrieve the top relevant chunks from
    Pinecone via our RAG pipeline and return them as a formatted context
    string that gets prepended to the agent's prompt. Returns empty string
    if no document_id given so agents still work without a document."""
    if not document_id:
        return ""
    try:
        chunks = retrieve_relevant_chunks(query, document_id)
        if not chunks:
            return ""
        return "\n\n[DOCUMENT CONTEXT — ground your analysis in these excerpts]\n" + \
               "\n---\n".join(chunks[:5]) + "\n[END DOCUMENT CONTEXT]\n\n"
    except Exception as e:
        print(f"[mcp] RAG retrieval failed for doc {document_id}: {e}")
        return ""


# ── Persistence helper ───────────────────────────────────────────────────────

def _persist_agent_run(user_id: str, agent: str, input_data: dict,
                       result: dict, document_id: Optional[str] = None):
    sb_insert("agent_runs", {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "agent": agent,
        "input": {**input_data, "document_id": document_id},
        "output": result,
        "model_used": settings.llm_model,
        "created_at": datetime.now().isoformat(),
    })


# ── Agent endpoints ──────────────────────────────────────────────────────────

@mcp_router.post("/suggest-controls")
async def suggest_controls(request: SmartSuggestionRequest, user: dict = Depends(require_auth)):
    doc_ctx = _fetch_doc_context(request.document_id, f"controls for {' '.join(request.target_frameworks)}")
    enriched_state = doc_ctx + request.current_state
    result = run_smart_control_suggestions(
        request.tech_stack, request.target_frameworks, enriched_state
    )
    result["document_id"] = request.document_id
    result["rag_grounded"] = bool(doc_ctx)
    _persist_agent_run(user["id"], "smart_control_advisor", request.dict(), result, request.document_id)
    return {"agent": "SmartControlAdvisor", "model": settings.llm_model, **result}


@mcp_router.post("/ai-auditor")
async def ai_auditor(request: AuditorRequest, user: dict = Depends(require_auth)):
    doc_ctx = _fetch_doc_context(request.document_id, "audit compliance verification evidence")
    enriched_context = doc_ctx + request.context
    result = run_ai_auditor(enriched_context, request.user_answers)
    result["document_id"] = request.document_id
    result["rag_grounded"] = bool(doc_ctx)
    _persist_agent_run(user["id"], "ai_auditor", request.dict(), result, request.document_id)
    return {"agent": "AIAuditor", "mode": "simulation", **result}


@mcp_router.post("/query")
async def natural_language_query(request: NLQRequest, user: dict = Depends(require_auth)):
    doc_ctx = _fetch_doc_context(request.document_id, request.question)
    enriched_context = {**request.org_context, "document_excerpts": doc_ctx}
    result = run_natural_language_query(request.question, enriched_context)
    result["document_id"] = request.document_id
    result["rag_grounded"] = bool(doc_ctx)
    _persist_agent_run(user["id"], "compliance_assistant", request.dict(), result, request.document_id)
    return {"agent": "ComplianceAssistant", "question": request.question, **result}


@mcp_router.post("/gap-detection")
async def gap_detection(request: GapDetectionRequest, user: dict = Depends(require_auth)):
    doc_ctx = _fetch_doc_context(request.document_id, f"compliance gaps {request.framework}")
    # Inject doc context as an extra synthetic "control" the gap agent can reference
    enriched_controls = request.controls
    if doc_ctx:
        enriched_controls = [{"_doc_context": doc_ctx}] + request.controls
    result = run_gap_detection(enriched_controls, request.framework)
    result["document_id"] = request.document_id
    result["rag_grounded"] = bool(doc_ctx)
    _persist_agent_run(user["id"], "gap_detector", request.dict(), result, request.document_id)
    return {"agent": "GapDetector", "framework": request.framework, **result}


@mcp_router.get("/agents")
async def list_agents():
    return {"agents": [
        {"id": "compliance_analyzer",   "name": "Compliance Analyzer",    "description": "Deep document compliance analysis with RAG + blockchain proof",          "endpoint": "/api/analyze",             "doc_aware": True,  "capabilities": ["document_analysis","rag","blockchain_proof"]},
        {"id": "smart_control_advisor", "name": "Smart Control Advisor",   "description": "AI control suggestions grounded in your uploaded document",             "endpoint": "/api/mcp/suggest-controls","doc_aware": True,  "capabilities": ["control_mapping","tool_recommendations","rag"]},
        {"id": "ai_auditor",            "name": "AI Auditor",              "description": "Simulate real compliance audits — optionally grounded in your document", "endpoint": "/api/mcp/ai-auditor",     "doc_aware": True,  "capabilities": ["audit_simulation","response_evaluation","rag"]},
        {"id": "compliance_assistant",  "name": "Compliance Assistant",    "description": "Ask questions about your document in plain English",                    "endpoint": "/api/mcp/query",          "doc_aware": True,  "capabilities": ["natural_language","plain_english_answers","rag"]},
        {"id": "gap_detector",          "name": "Gap Detector",            "description": "Find missing controls — optionally grounded in your document",          "endpoint": "/api/mcp/gap-detection",  "doc_aware": True,  "capabilities": ["gap_analysis","risk_identification","rag"]},
    ]}


@mcp_router.get("/history")
async def agent_history(user: dict = Depends(require_auth)):
    rows = sb_select("agent_runs", {"user_id": user["id"]}, limit=50)
    return {"runs": rows, "total": len(rows)}
