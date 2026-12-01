from fastapi import APIRouter, Depends, HTTPException, Header, Request

from agents.planner import run_planner
from agents.quiz_generator import generate_quiz
from config import now_wib
from db import db
from security import verify_pubsub_push
from services.notifications import notify_submission
from services.queue import decode_envelope
from services import repo

router = APIRouter(prefix="/worker")


def _claim(message_id: str, name: str) -> bool:
    """Idempotency: returns False if this message was already processed."""
    ref = db.collection("processed_events").document(f"{name}_{message_id}")
    if ref.get().exists:
        return False
    ref.set({"processed_at": now_wib().isoformat()})
    return True


@router.post("/generate", dependencies=[Depends(verify_pubsub_push)])
async def worker_generate(request: Request):
    body = await request.json()
    try:
        payload = decode_envelope(body)
    except Exception:
        return {"status": "dropped"}  # malformed: ack so it does not retry forever

    if not payload.get("message_id") or not _claim(payload["message_id"], "generate"):
        return {"status": "duplicate"}

    sid, qdate = payload["student_id"], payload["quiz_date"]

    try:
        student = repo.get_student(sid)

        if not student:
            return {"status": "student_not_found"}

        if not student.get("is_active", True):
            return {"status": "paused"}

        run_planner(sid, "daily")
        result = generate_quiz(sid, qdate)

    except Exception as e:
        db.collection("processed_events").document(
            f"generate_{payload['message_id']}"
        ).delete()
        raise HTTPException(500, f"generate gagal: {e}")

    return {"status": result}


@router.post("/quiz-submitted", dependencies=[Depends(verify_pubsub_push)])
async def worker_submitted(request: Request):
    body = await request.json()
    try:
        payload = decode_envelope(body)
    except Exception:
        return {"status": "dropped"}

    if not payload.get("message_id") or not _claim(payload["message_id"], "submitted"):
        return {"status": "duplicate"}

    sid, qdate = payload["student_id"], payload["quiz_date"]
    try:
        run_planner(sid, "quiz_submitted")
        notify_submission(sid, qdate)
    except Exception as e:
        db.collection("processed_events").document(f"submitted_{payload['message_id']}").delete()
        raise HTTPException(500, f"quiz-submitted gagal: {e}")
    return {"status": "ok"}