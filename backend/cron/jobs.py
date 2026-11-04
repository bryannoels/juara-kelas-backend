from datetime import date as Date, timedelta

from agents.planner import run_planner
from agents.quiz_generator import generate_quiz
from config import now_wib
from services import repo
from services.email import create_magic_link, send_quiz_email, send_reminder_email


def _each_student(fn) -> dict:
    results = {}
    for student in repo.list_students():
        if not student.get("is_active", True):
            continue
        try:
            results[student["id"]] = fn(student)
        except Exception as e:
            results[student["id"]] = f"error: {e}"
    return results


def job_generate(quiz_date: str) -> dict:
    def run(student):
        sid = student["id"]
        plan = repo.get_plan(sid)
        fresh_today = plan.get("generated_at", "").startswith(now_wib().date().isoformat())
        if not plan["days"].get(quiz_date) or not fresh_today:
            run_planner(sid, "daily")
        return generate_quiz(sid, quiz_date)
    return _each_student(run)


def job_email(quiz_date: str) -> dict:
    def run(student):
        if not quiz:
            return "waiting"
        if quiz.get("email_sent_at") or not student.get("email"):
            return "skipped"
        sid = student["id"]
        quiz = repo.get_quiz(sid, quiz_date)
        if not quiz or quiz.get("email_sent_at") or not student.get("email"):
            return "skipped"
        link = create_magic_link(sid, quiz_date)
        send_quiz_email(student["email"], student.get("name", "Pelajar"), quiz["subject"], link)
        repo.update_quiz(sid, quiz_date, {"email_sent_at": now_wib().isoformat()})
        return "sent"
    return _each_student(run)


def job_remind(quiz_date: str, slot: str) -> dict:
    def run(student):
        sid = student["id"]
        quiz = repo.get_quiz(sid, quiz_date)
        if not quiz or quiz.get("is_completed") or quiz.get("is_opened") or quiz.get("started_at"):
            return "skipped"
        if not student.get("email"):
            return "skipped"
        link = create_magic_link(sid, quiz_date)
        send_reminder_email(student["email"], student.get("name", "Pelajar"), quiz["subject"], slot, link)
        return "sent"
    return _each_student(run)


def job_cutoff(quiz_date: str) -> dict:
    next_date = (Date.fromisoformat(quiz_date) + timedelta(days=1)).isoformat()

    def run(student):
        sid = student["id"]
        quiz = repo.get_quiz(sid, quiz_date)
        status = "rest"
        if quiz and not quiz.get("is_completed"):
            if not quiz.get("missed_at"):
                repo.update_quiz(sid, quiz_date, {"missed_at": now_wib().isoformat()})
            status = "missed"
        elif quiz:
            status = "completed"
        repo.lock_plan_day(sid, next_date)
        if status == "missed":
            run_planner(sid, "cutoff_missed")
        return status
    return _each_student(run)


JOB_RUNNERS = {
    "generate": job_generate,
    "email": job_email,
    "remind_evening": lambda d: job_remind(d, "evening"),
    "remind_midnight": lambda d: job_remind(d, "midnight"),
    "cutoff": job_cutoff,
}