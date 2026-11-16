import random
import time
from datetime import datetime, timedelta

from config import (
    CRON_LOOKBACK,
    JOB_MAX_ATTEMPTS,
    JOB_RETRY_BASE_SECONDS,
    JOB_RETRY_JITTER_SECONDS,
    JOB_START_DELAY_SECONDS,
    GENERATE_VIA_QUEUE,
    now_wib,
)
from cron.jobs import JOB_RUNNERS
from db import db
from services.queue import publish_generate

# name, hour (Asia/Jakarta), quiz_day_shift
# Jobs after midnight belong to the quiz of the previous calendar date.
SCHEDULE = [
    ("generate", 11, 0),
    ("email", 12, 0),
    ("remind_evening", 19, 0),
    ("remind_midnight", 0, -1),
    ("cutoff", 1, -1),
]


def _latest_occurrence(hour: int, now: datetime) -> datetime:
    occ = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    return occ if occ <= now else occ - timedelta(days=1)


def _has_failed(results: dict) -> bool:
    return any(str(v).startswith("error") or v == "waiting" for v in results.values())


def _run_with_retry(name: str, quiz_date: str) -> tuple[dict, int]:
    """Random start delay, then up to JOB_MAX_ATTEMPTS tries with jittered waits."""
    time.sleep(random.uniform(*JOB_START_DELAY_SECONDS))

    results: dict = {}
    for attempt in range(1, JOB_MAX_ATTEMPTS + 1):
        try:
            results = JOB_RUNNERS[name](quiz_date)
        except Exception as e:
            results = {"error": str(e)}

        if not _has_failed(results):
            return results, attempt
        if attempt < JOB_MAX_ATTEMPTS:
            wait = JOB_RETRY_BASE_SECONDS + random.uniform(*JOB_RETRY_JITTER_SECONDS)
            print(f"[cron] {name} {quiz_date} attempt {attempt} failed, retrying in {wait:.0f}s")
            time.sleep(wait)
    return results, JOB_MAX_ATTEMPTS


def tick(now: datetime | None = None) -> dict:
    """Run every due job that hasn't completed for its quiz date. Safe to call repeatedly."""
    now = now or now_wib()
    report = {}
    for name, hour, shift in SCHEDULE:
        occ = _latest_occurrence(hour, now)
        if now - occ > CRON_LOOKBACK:
            report[name] = "outside_window"
            continue
        quiz_date = (occ.date() + timedelta(days=shift)).isoformat()
        key = f"{name}_{quiz_date}"
        ref = db.collection("cron_runs").document(key)
        snap = ref.get()
        if snap.exists and snap.to_dict().get("done"):
            report[key] = "done"
            continue

        if name == "generate" and GENERATE_VIA_QUEUE:
            from services import repo
            for student in repo.list_students():
                if student.get("is_active", True):
                    publish_generate(student["id"], quiz_date)
            report[key] = "dispatched"
            continue
        
        results, attempts = _run_with_retry(name, quiz_date)
        done = not _has_failed(results)
        ref.set({
            "done": done,
            "attempts": attempts,
            "results": results,
            "ran_at": now.isoformat(),
        })
        report[key] = {"done": done, "attempts": attempts, "results": results}
    return report