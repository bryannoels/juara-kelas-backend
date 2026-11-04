from datetime import datetime, timedelta

from config import CRON_LOOKBACK, now_wib
from cron.jobs import JOB_RUNNERS
from db import db

# name, hour (Asia/Jakarta), quiz_day_shift
# Jobs after midnight belong to the quiz of the previous calendar date.
SCHEDULE = [
    ("generate", 13, 0),
    ("email", 14, 0),
    ("remind_evening", 19, 0),
    ("remind_midnight", 0, -1),
    ("cutoff", 1, -1),
]


def _latest_occurrence(hour: int, now: datetime) -> datetime:
    occ = now.replace(hour=hour, minute=0, second=0, microsecond=0)
    return occ if occ <= now else occ - timedelta(days=1)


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
        try:
            results = JOB_RUNNERS[name](quiz_date)
        except Exception as e:
            results = {"error": str(e)}
        done = not any(str(v).startswith("error") or v == "waiting" for v in results.values())
        ref.set({"done": done, "results": results, "ran_at": now.isoformat()})
        report[key] = {"done": done, "results": results}
    return report