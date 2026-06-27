"""
Supabase client — used for persisting all data:
  - documents, analysis_results, risks, incidents, controls,
    vendors, employees, policies, audit_sessions, compliance_logs
  - auth: JWT verification for protected routes
"""
from supabase import create_client, Client
from backend.app.core.config import settings
import logging

logger = logging.getLogger(__name__)

_supabase: Client | None = None

def get_supabase() -> Client | None:
    """Return Supabase client, or None if not configured (falls back to in-memory)."""
    global _supabase
    if _supabase is None and settings.supabase_url and settings.supabase_service_key:
        try:
            _supabase = create_client(settings.supabase_url, settings.supabase_service_key)
            logger.info("[supabase] Connected to %s", settings.supabase_url)
        except Exception as e:
            logger.error("[supabase] Connection failed: %s", e)
    return _supabase


def sb_insert(table: str, data: dict) -> dict | None:
    """Insert a row; returns inserted row or None on failure."""
    db = get_supabase()
    if db is None:
        return None
    try:
        res = db.table(table).insert(data).execute()
        return res.data[0] if res.data else None
    except Exception as e:
        logger.error("[supabase] insert %s failed: %s", table, e)
        return None


def sb_select(table: str, filters: dict = {}, limit: int = 200) -> list:
    """Select rows with optional eq filters."""
    db = get_supabase()
    if db is None:
        return []
    try:
        q = db.table(table).select("*").limit(limit)
        for k, v in filters.items():
            q = q.eq(k, v)
        res = q.order("created_at", desc=True).execute()
        return res.data or []
    except Exception as e:
        logger.error("[supabase] select %s failed: %s", table, e)
        return []


def sb_update(table: str, id: str, data: dict) -> dict | None:
    """Update a row by id."""
    db = get_supabase()
    if db is None:
        return None
    try:
        res = db.table(table).update(data).eq("id", id).execute()
        return res.data[0] if res.data else None
    except Exception as e:
        logger.error("[supabase] update %s/%s failed: %s", table, id, e)
        return None


def sb_delete(table: str, id: str) -> bool:
    """Delete a row by id."""
    db = get_supabase()
    if db is None:
        return False
    try:
        db.table(table).delete().eq("id", id).execute()
        return True
    except Exception as e:
        logger.error("[supabase] delete %s/%s failed: %s", table, id, e)
        return False


def verify_jwt(token: str) -> dict | None:
    """Verify a Supabase JWT and return user payload, or None if invalid."""
    db = get_supabase()
    if db is None:
        return None
    try:
        user = db.auth.get_user(token)
        return {"id": user.user.id, "email": user.user.email} if user else None
    except Exception as e:
        logger.warning("[supabase] JWT verify failed: %s", e)
        return None
