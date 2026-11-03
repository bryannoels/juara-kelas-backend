import httpx

from config import TELEGRAM_ADMIN_CHAT_ID, TELEGRAM_BOT_TOKEN


def send(text: str, chat_id: str | None = None) -> None:
    """Plain text on purpose: student names can't break the message formatting."""
    if not TELEGRAM_BOT_TOKEN:
        print("[telegram] TELEGRAM_BOT_TOKEN belum diisi")
        return
    try:
        r = httpx.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
            json={"chat_id": chat_id or TELEGRAM_ADMIN_CHAT_ID, "text": text[:4000]},
            timeout=10,
        )
        r.raise_for_status()
    except Exception as e:
        print(f"[telegram] gagal kirim: {e}")