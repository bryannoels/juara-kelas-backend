import base64
import hmac
import json
import secrets
import time
from datetime import timezone
import logging

from fastapi import Cookie, Header, HTTPException, Response
from google.oauth2 import id_token as google_id_token
from google.auth.transport import requests as google_requests

from config import ADMIN_TOKEN_SECRET, ADMIN_TOKEN_TTL, COOKIE_SECURE, CRON_SECRET, now_wib, session_expiry, PUBSUB_AUDIENCE, PUBSUB_INVOKER_EMAIL
from db import db, sha

SESSION_COOKIE = "jk_session"
LOGIN_WINDOW_S = 600
LOGIN_MAX = 5

logger = logging.getLogger(__name__)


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

# ---- Student sessions (token returned to the client; cookie kept as a fallback) ----
def create_student_session(response: Response, student_id: str) -> str:
    token = secrets.token_urlsafe(32)
    now = now_wib()
    expires = session_expiry(now)

    db.collection("sessions").document(sha(token)).set({
        "student_id": student_id,
        "expires_at": expires,
    })
    logger.info("SESSION CREATE: now=%s, expires=%s", now.isoformat(), expires.isoformat())

    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        expires=expires.astimezone(timezone.utc),
        path="/",
    )
    return token


def require_student(
    authorization: str | None = Header(default=None),
    jk_session: str | None = Cookie(default=None),
) -> str:
    token = ""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    token = token or jk_session or ""

    expired = HTTPException(401, "Sesi berakhir. Buka lagi link dari email.")
    if not token:
        logger.warning("SESSION CHECK: no token in header or cookie")
        raise expired

    snap = db.collection("sessions").document(sha(token)).get()
    if not snap.exists:
        logger.warning("SESSION CHECK: session document not found")
        raise expired

    data = snap.to_dict() or {}
    expires = data.get("expires_at")
    if not expires or expires <= now_wib():
        logger.warning("SESSION CHECK: session expired or missing expiry")
        raise expired

    logger.info("SESSION CHECK: authentication successful")
    return data["student_id"]


def verify_pubsub_push(authorization: str | None = Header(default=None)) -> None:
    """Accept only pushes carrying a Google-signed OIDC token from the invoker service account."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Token push tidak ada.")
    token = authorization[7:].strip()
    try:
        claims = google_id_token.verify_oauth2_token(
            token, google_requests.Request(), audience=PUBSUB_AUDIENCE
        )
    except ValueError:
        raise HTTPException(401, "Token push tidak valid.")
    if claims.get("email") != PUBSUB_INVOKER_EMAIL or not claims.get("email_verified"):
        raise HTTPException(403, "Pengirim tidak diizinkan.")