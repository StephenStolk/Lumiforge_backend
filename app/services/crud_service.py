from backend.app.core.supabase import sb_insert, sb_select, sb_update, sb_delete, get_supabase
from fastapi import HTTPException


def create_record(table: str, user_id: str, data: dict) -> dict:
    payload = {**data, "user_id": user_id}
    result = sb_insert(table, payload)
    if result is None:
        raise HTTPException(status_code=500, detail=f"Failed to create record in {table}")
    return result


def list_records(table: str, user_id: str, extra_filters: dict = {}) -> list:
    filters = {"user_id": user_id, **extra_filters}
    return sb_select(table, filters=filters)


def get_record(table: str, user_id: str, record_id: str) -> dict:
    db = get_supabase()
    if db is None:
        raise HTTPException(status_code=500, detail="Supabase not configured")
    res = db.table(table).select("*").eq("id", record_id).eq("user_id", user_id).execute()
    if not res.data:
        raise HTTPException(status_code=404, detail="Record not found")
    return res.data[0]


def update_record(table: str, user_id: str, record_id: str, data: dict) -> dict:
    # Ensure the record belongs to this user before updating
    get_record(table, user_id, record_id)
    clean_data = {k: v for k, v in data.items() if v is not None}
    result = sb_update(table, record_id, clean_data)
    if result is None:
        raise HTTPException(status_code=500, detail="Update failed")
    return result


def delete_record(table: str, user_id: str, record_id: str) -> bool:
    get_record(table, user_id, record_id)
    return sb_delete(table, record_id)