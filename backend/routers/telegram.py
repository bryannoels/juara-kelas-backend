import hmac

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from config import TELEGRAM_ADMIN_CHAT_ID, TELEGRAM_WEBHOOK_SECRET
from services.bot import handle_command

router = APIRouter(prefix="/telegram")


@router.post("/webhook")
async def webhook(
    request: Request,
    background: BackgroundTasks,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
):
    if not TELEGRAM_WEBHOOK_SECRET or not hmac.compare_digest(
        x_telegram_bot_api_secret_token or "", TELEGRAM_WEBHOOK_SECRET
    ):
        raise HTTPException(401)

    update = await request.json()
    msg = update.get("message") or {}
    chat_id = str((msg.get("chat") or {}).get("id", ""))

    # Strangers get no response at all.
    if chat_id != str(TELEGRAM_ADMIN_CHAT_ID):
        return {"ok": True}

    text = (msg.get("text") or "").strip()
    if text.startswith("/"):
        background.add_task(handle_command, text)
    return {"ok": True}