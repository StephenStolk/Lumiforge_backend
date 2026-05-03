from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.routes import router
from app.api.monitoring_routes import monitoring_router
from app.api.risk_routes import risk_router
from app.api.vendor_routes import vendor_router
from app.api.employee_routes import employee_router
from app.api.policy_routes import policy_router
from app.api.incident_routes import incident_router
from app.api.audit_routes import audit_router
from app.api.control_routes import control_router
from app.api.mcp_routes import mcp_router

origins = [o.strip() for o in settings.cors_origins.split(",")]

app = FastAPI(
    title="Lumiforge — AI Compliance Copilot",
    description="Production-grade compliance platform: RAG, MCP agents, Supabase, Solana blockchain.",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router,           prefix="/api")
app.include_router(monitoring_router,prefix="/api/monitoring")
app.include_router(risk_router,      prefix="/api/risk")
app.include_router(vendor_router,    prefix="/api/vendors")
app.include_router(employee_router,  prefix="/api/employees")
app.include_router(policy_router,    prefix="/api/policies")
app.include_router(incident_router,  prefix="/api/incidents")
app.include_router(audit_router,     prefix="/api/audit")
app.include_router(control_router,   prefix="/api/controls")
app.include_router(mcp_router,       prefix="/api/mcp")

@app.get("/")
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
