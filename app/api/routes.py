from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from pydantic import BaseModel
from app.services.document_service import extract_text_from_pdf, chunk_text, hash_document
from app.rag.embeddings import generate_embeddings
from app.rag.vector_store import upsert_chunk
from app.agents.compliance_agent import run_compliance_analysis
from app.blockchain.solana_service import store_audit_record, verify_document_on_chain
from app.core.supabase import sb_insert, sb_select
from app.core.auth import require_auth
import uuid, hashlib

router = APIRouter()

# In-memory fallback when Supabase not configured
_doc_store: dict = {}

class AnalyzeRequest(BaseModel):
    document_id: str
    query: str = ""


def _shape_response(result: dict, tx_id: str, document_id: str, query: str) -> dict:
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
async def upload_document(file: UploadFile = File(...), user: dict = Depends(require_auth)):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files supported")
    content = await file.read()
    text = extract_text_from_pdf(content)
    if not text:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")

    chunks = chunk_text(text)
    doc_hash = hash_document(content)
    doc_id = str(uuid.uuid4())

    embeddings = generate_embeddings(chunks)
    upsert_chunk(doc_id, chunks, embeddings)

    doc_record = {
        "id": doc_id,
        "user_id": user["id"],
        "filename": file.filename,
        "hash": doc_hash,
        "chunk_count": len(chunks),
        "text_preview": text[:500],
    }

    # Persist to Supabase, fallback to memory
    persisted = sb_insert("documents", doc_record)
    if not persisted:
        _doc_store[doc_id] = {"filename": file.filename, "hash": doc_hash, "chunks": chunks}

    return {"document_id": doc_id, "filename": file.filename, "hash": doc_hash, "chunk_count": len(chunks)}


@router.post("/analyze")
async def analyze_compliance(request: AnalyzeRequest, user: dict = Depends(require_auth)):
    # Get doc hash from Supabase or fallback store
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
        "id": str(uuid.uuid4()),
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
    # Fallback to memory
    return {"documents": [
        {"id": k, "filename": v["filename"], "hash": v["hash"]}
        for k, v in _doc_store.items()
    ]}


@router.get("/analysis-history")
async def analysis_history(user: dict = Depends(require_auth)):
    rows = sb_select("analysis_results", {"user_id": user["id"]}, limit=50)
    return {"results": rows}
