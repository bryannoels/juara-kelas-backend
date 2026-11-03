import base64
import hmac
import json
import secrets
import time
from datetime import timezone

from fastapi import Cookie, Header, HTTPException, Response

from config import ADMIN_TOKEN_SECRET, ADMIN_TOKEN_TTL, COOKIE_SECURE, CRON_SECRET, now_wib, session_expiry
from db import db, sha

SESSION_COOKIE = "jk_session"
LOGIN_WINDOW_S = 600
LOGIN_MAX = 5


# ---- Admin bearer tokens (HMAC-signed, expiring) ----

def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload: str) -> str:
    return hmac.new(ADMIN_TOKEN_SECRET.encode(), payload.encode(), "sha256").hexdigest()


def create_admin_token() -> str:
    payload = _b64(json.dumps({"role": "admin", "exp": int(time.time()) + ADMIN_TOKEN_TTL}).encode())
    return f"{payload}.{_sign(payload)}"


def verify_admin_token(token: str) -> bool:
    if not ADMIN_TOKEN_SECRET or not token or "." not in token:
        return False
    payload, signature = token.split(".", 1)
    if not hmac.compare_digest(signature, _sign(payload)):
        return False
    try:
        return json.loads(_unb64(payload)).get("exp", 0) > time.time()
    except ValueError:
        return False


def require_admin(authorization: str | None = Header(default=None)) -> None:
    token = ""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if not verify_admin_token(token):
        raise HTTPException(401, "Sesi admin tidak valid atau sudah habis.")


def require_admin_or_cron(
    authorization: str | None = Header(default=None),
    x_cron_key: str | None = Header(default=None),
) -> None:
    if CRON_SECRET and x_cron_key and hmac.compare_digest(x_cron_key, CRON_SECRET):
        return
    require_admin(authorization)


# ---- Login rate limit (in Firestore, so it survives Cloud Run cold starts) ----

def check_login_rate(ip: str):
    ref = db.collection("login_attempts").document(sha(ip))
    failures = (ref.get().to_dict() or {}).get("failures", [])
    recent = [t for t in failures if t > time.time() - LOGIN_WINDOW_S]
    if len(recent) >= LOGIN_MAX:
        raise HTTPException(429, "Terlalu banyak percobaan. Coba lagi dalam 10 menit.")
    return ref, recent


# ---- Student sessions (httpOnly cookie, valid until 01:00 WIB) ----

def create_student_session(response: Response, student_id: str) -> None:
    token = secrets.token_urlsafe(32)
    expires = session_expiry(now_wib())
    db.collection("sessions").document(sha(token)).set({"student_id": student_id, "expires_at": expires})
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        expires=expires.astimezone(timezone.utc),
        path="/",
    )


def require_student(jk_session: str | None = Cookie(default=None)) -> str:
    expired = HTTPException(401, "Sesi berakhir. Buka lagi link dari email.")
    if not jk_session:
        raise expired
    snap = db.collection("sessions").document(sha(jk_session)).get()
    data = snap.to_dict() if snap.exists else None
    if not data or data["expires_at"] <= now_wib():
        raise expired
    return data["student_id"]