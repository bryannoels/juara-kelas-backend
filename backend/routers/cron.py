from fastapi import APIRouter, Depends, HTTPException

from config import active_quiz_date, now_wib
from cron.dispatcher import tick
from cron.jobs import JOB_RUNNERS
from security import require_admin_or_cron

router = APIRouter(prefix="/cron", dependencies=[Depends(require_admin_or_cron)])


@router.post("/tick")
def run_due_jobs():
    return tick()


@router.post("/run/{job}")
def run_job_now(job: str, quiz_date: str | None = None):
    if job not in JOB_RUNNERS:
        raise HTTPException(404, f"Job tidak dikenal: {job}")
    if quiz_date is None:
        base = active_quiz_date(now_wib())
        quiz_date = (base - __import__("datetime").timedelta(days=1) if job == "cutoff" else base).isoformat()
    return {"job": job, "quiz_date": quiz_date, "results": JOB_RUNNERS[job](quiz_date)}