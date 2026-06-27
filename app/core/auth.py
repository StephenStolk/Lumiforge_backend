"""
Auth middleware — verifies Supabase JWT from Authorization header.
Routes decorated with `Depends(require_auth)` are protected.
In development mode (app_env=development), auth is bypassed with a mock user.
"""
from fastapi import Header, HTTPException, Depends
from backend.app.core.supabase import verify_jwt
from backend.app.core.config import settings
from typing import Optional

MOCK_USER = {"id": "dev-user-001", "email": "dev@lumiforge.local"}

async def require_auth(authorization: Optional[str] = Header(None)) -> dict:
    """Dependency: returns user dict or raises 401."""
    # Bypass in dev mode
    if settings.app_env == "development":
        return MOCK_USER

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")

    token = authorization.split(" ", 1)[1]
    user = verify_jwt(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return user


async def optional_auth(authorization: Optional[str] = Header(None)) -> dict | None:
    """Dependency: returns user dict or None (for public endpoints that can show more when authed)."""
    if settings.app_env == "development":
        return MOCK_USER
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.split(" ", 1)[1]
    return verify_jwt(token)
