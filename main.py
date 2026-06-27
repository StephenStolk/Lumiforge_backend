from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.routes import router
from app.api.monitoring_routes import monitoring_router
from app.api.risk_routes import router as risk_router
from app.api.vendor_routes import router as vendor_router
from app.api.employee_routes import router as employee_router
from app.api.policy_routes import router as policy_router
from app.api.incident_routes import router as incident_router
from app.api.audit_routes import audit_router
from app.api.control_routes import router as control_router
from app.api.mcp_routes import mcp_router

origins = [o.strip() for o in settings.cors_origins.split(",")]

app = FastAPI(
    title="Lumiforge — AI GRC Platform",
    description="Production-grade GRC platform: RAG, MCP agents, Supabase, Solana blockchain.",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# All routers mounted at /api — each router already includes the resource name
# in its own path decorators (e.g. @router.post("/risks")), so the final URLs are:
# /api/upload, /api/analyze, /api/risks, /api/incidents, /api/controls, etc.
app.include_router(router,            prefix="/api",            tags=["Compliance"])
app.include_router(monitoring_router, prefix="/api/monitoring", tags=["Monitoring"])
app.include_router(risk_router,       prefix="/api",            tags=["Risks"])
app.include_router(vendor_router,     prefix="/api",            tags=["Vendors"])
app.include_router(employee_router,   prefix="/api",            tags=["Employees"])
app.include_router(policy_router,     prefix="/api",            tags=["Policies"])
app.include_router(incident_router,   prefix="/api",            tags=["Incidents"])
app.include_router(audit_router,      prefix="/api/audit",      tags=["Audit"])
app.include_router(control_router,    prefix="/api",            tags=["Controls"])
app.include_router(mcp_router,        prefix="/api/mcp",        tags=["MCP Agents"])


@app.get("/", tags=["Health"])
def health_check():
    from app.core.supabase import get_supabase
    sb = get_supabase()
    return {
        "status": "ok",
        "product": "Lumiforge",
        "version": "3.0.0",
        "llm": settings.llm_model,
        "embedding": settings.embedding_model,
        "supabase": "connected" if sb else "not configured (in-memory fallback)",
        "env": settings.app_env,
    }
