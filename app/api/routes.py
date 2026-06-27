from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from pydantic import BaseModel
from app.services.document_service import extract_text_from_pdf, chunk_text, hash_document
from app.rag.embeddings import generate_embeddings
from app.rag.vector_store import upsert_chunk
from app.agents.compliance_agent import run_compliance_analysis
from app.blockchain.solana_service import store_audit_record, verify_document_on_chain
from app.core.auth import require_auth
from app.core.supabase import sb_insert, sb_select
import hashlib

router = APIRouter()

# In-memory fallback only used if Supabase insert fails (keeps the demo usable
# even with Supabase misconfigured, mirroring the resilience pattern already
# used in compliance_agent.py's model fallback chain)
_doc_store: dict = {}

class AnalyzeRequest(BaseModel):
    document_id: str
    query: str = ""

def _shape_response(result: dict, tx_id: str, document_id: str, query: str) -> dict:
    """Maps compliance_agent's raw LLM JSON onto the richer analysis_results
    schema (framework_results, compliance_score, etc.)."""
    overall_status = result.get("status", "WARNING")
    compliance_score = result.get("overall_score", 0)
    summary = result.get("explanation", "")
    framework_mapping: dict = result.get("framework_mapping", {})
    issues: list = result.get("issues", [])
    remediation: list = result.get("remediation", [])
    controls_affected: list = result.get("controls_affected", [])
    risk_level: str = result.get("risk_level", "MEDIUM")
    control_status = "PASS" if overall_status == "PASS" else ("FAIL" if overall_status == "FAIL" else "WARNING")

    framework_results = {}
    for fw, control_ids in framework_mapping.items():
        controls = []
        for i, cid in enumerate(control_ids):
            finding = issues[i] if i < len(issues) else ""
            controls.append({
                "control_id": cid,
                "control_name": controls_affected[i] if i < len(controls_affected) else cid,
                "status": control_status,
                "finding": finding,
            })
        framework_results[fw] = {"status": overall_status, "score": compliance_score, "controls": controls}

    recommendations = remediation + result.get("next_steps", [])

    return {
        "document_id": document_id,
        "query": query,
        "overall_status": overall_status,
        "compliance_score": compliance_score,
        "risk_level": risk_level,
        "summary": summary,
        "blockchain_tx": tx_id,
        "framework_results": framework_results,
        "recommendations": recommendations,
        "citations": result.get("citations", []),
        "issues": issues,
    }

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    user: dict = Depends(require_auth)
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files supported")

    content = await file.read()
    text = extract_text_from_pdf(content)

    if not text:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")

    chunks = chunk_text(text)
    doc_hash = hash_document(content)

    # Persist to Supabase documents table (sb_insert lets the DB generate the UUID)
    doc_record = sb_insert("documents", {
        "user_id": user["id"],
        "filename": file.filename,
        "hash": doc_hash,
        "chunk_count": len(chunks),
        "text_preview": text[:500]
    })

    if doc_record is not None:
        doc_id = doc_record["id"]
    else:
        # Supabase unavailable — fall back to memory so the demo still works
        import uuid
        doc_id = str(uuid.uuid4())
        _doc_store[doc_id] = {"filename": file.filename, "hash": doc_hash, "chunks": chunks}

    embeddings = generate_embeddings(chunks)
    upsert_chunk(doc_id, chunks, embeddings)

    return {
        "document_id": doc_id,
        "filename": file.filename,
        "hash": doc_hash,
        "chunk_count": len(chunks)
    }

@router.post("/analyze")
async def analyze_compliance(
    request: AnalyzeRequest,
    user: dict = Depends(require_auth)
):
    rows = sb_select("documents", {"id": request.document_id, "user_id": user["id"]})
    if rows:
        doc_hash = rows[0]["hash"]
    elif request.document_id in _doc_store:
        doc_hash = _doc_store[request.document_id]["hash"]
    else:
        raise HTTPException(status_code=404, detail="Document not found. Please upload first.")

    result = run_compliance_analysis(request.query, request.document_id)
    result_hash = hashlib.sha256(str(result).encode()).hexdigest()
    tx_id = store_audit_record(doc_hash, result_hash, result.get("risk_level", "UNKNOWN"))
    shaped = _shape_response(result, tx_id, request.document_id, request.query)

    # Persist analysis result to Supabase
    sb_insert("analysis_results", {
        "user_id": user["id"],
        "document_id": request.document_id,
        "query": request.query,
        "overall_status": shaped["overall_status"],
        "compliance_score": shaped["compliance_score"],
        "risk_level": shaped["risk_level"],
        "summary": shaped["summary"],
        "blockchain_tx": tx_id,
        "framework_results": shaped["framework_results"],
        "recommendations": shaped["recommendations"],
    })

    # Also log as an agent run for the unified /api/mcp/history view
    sb_insert("agent_runs", {
        "user_id": user["id"],
        "agent": "compliance_analyzer",
        "input": {"query": request.query, "document_id": request.document_id},
        "output": shaped,
        "model_used": result.get("_model_used", "unknown"),
    })

    return shaped

@router.get("/verify/{document_id}")
async def verify_document(document_id: str, user: dict = Depends(require_auth)):
    rows = sb_select("documents", {"id": document_id})
    doc_hash = rows[0]["hash"] if rows else _doc_store.get(document_id, {}).get("hash", "")
    if not doc_hash:
        raise HTTPException(status_code=404, detail="Document not found")
    on_chain = verify_document_on_chain(doc_hash)
    return {"document_id": document_id, "hash": doc_hash, **on_chain}

@router.get("/documents")
async def list_documents(user: dict = Depends(require_auth)):
    rows = sb_select("documents", {"user_id": user["id"]})
    if rows:
        return {"documents": rows}
    return {"documents": [
        {"id": k, "filename": v["filename"], "hash": v["hash"]}
        for k, v in _doc_store.items()
    ]}

@router.get("/analysis-history")
async def analysis_history(user: dict = Depends(require_auth)):
    rows = sb_select("analysis_results", {"user_id": user["id"]}, limit=50)
    from app.core.supabase import get_supabase
    db = get_supabase()
    if db and rows:
        doc_ids = list({r["document_id"] for r in rows if r.get("document_id")})
        if doc_ids:
            try:
                docs_res = db.table("documents").select("id,filename").in_("id", doc_ids).execute()
                doc_map = {d["id"]: d["filename"] for d in (docs_res.data or [])}
                for r in rows:
                    r["filename"] = doc_map.get(r.get("document_id"), "Unknown")
            except Exception:
                pass
    return rows