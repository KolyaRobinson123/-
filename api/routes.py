import hashlib
import hmac
import json
import logging
from urllib.parse import parse_qsl

from fastapi import APIRouter, HTTPException, Header, Query
from fastapi.responses import FileResponse
from typing import Optional

from config import BOT_TOKEN, OWNER_ID, API_SECRET
from database import get_messages, get_stats, get_message

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


def validate_init_data(init_data: str) -> dict:
    """Проверка Telegram WebApp initData"""
    try:
        parsed = dict(parse_qsl(init_data, keep_blank_values=True))
        received_hash = parsed.pop("hash", None)
        if not received_hash:
            return {}

        data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
        secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calculated = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

        if not hmac.compare_digest(calculated, received_hash):
            return {}

        user_data = parsed.get("user")
        if user_data:
            return json.loads(user_data)
        return {}
    except Exception as e:
        logger.warning(f"initData validation error: {e}")
        return {}


def check_access(init_data: Optional[str], x_api_secret: Optional[str] = None) -> bool:
    # Для отладки можно проходить по секрету
    if x_api_secret and x_api_secret == API_SECRET:
        return True
    if not init_data:
        return False
    user = validate_init_data(init_data)
    if not user:
        return False
    return user.get("id") == OWNER_ID


@router.get("/messages")
async def api_messages(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    search: Optional[str] = None,
    filter: str = Query("all", pattern="^(all|deleted|edited|media)$"),
    init_data: Optional[str] = Header(None, alias="X-Telegram-Init-Data"),
    x_api_secret: Optional[str] = Header(None, alias="X-API-Secret"),
):
    if not check_access(init_data, x_api_secret):
        raise HTTPException(status_code=403, detail="Access denied")

    messages = await get_messages(limit=limit, offset=offset, search=search, filter_type=filter)
    return {"ok": True, "messages": messages, "count": len(messages)}


@router.get("/stats")
async def api_stats(
    init_data: Optional[str] = Header(None, alias="X-Telegram-Init-Data"),
    x_api_secret: Optional[str] = Header(None, alias="X-API-Secret"),
):
    if not check_access(init_data, x_api_secret):
        raise HTTPException(status_code=403, detail="Access denied")

    stats = await get_stats()
    return {"ok": True, "stats": stats}


@router.get("/message/{chat_id}/{message_id}")
async def api_one_message(
    chat_id: int,
    message_id: int,
    init_data: Optional[str] = Header(None, alias="X-Telegram-Init-Data"),
    x_api_secret: Optional[str] = Header(None, alias="X-API-Secret"),
):
    if not check_access(init_data, x_api_secret):
        raise HTTPException(status_code=403, detail="Access denied")

    msg = await get_message(chat_id, message_id)
    if not msg:
        raise HTTPException(status_code=404, detail="Not found")
    return {"ok": True, "message": msg}
