from datetime import date as Date, datetime, timedelta

from config import TIME_LIMIT, active_quiz_date, now_wib, quiz_close_at, quiz_open_at
from services import repo


def parse_date(text: str) -> Date:
    return Date.fromisoformat(text)  # raises ValueError on bad format


def current_quiz_date(student_id: str, now: datetime) -> Date:
    """
    Which quiz the student is looking at right now. Usually the active one, but:
    - a late starter in the 60-minute window keeps the previous quiz, even after 01:00
    - an unfinished previous quiz stays visible (as 'lewat') until today's quiz opens
    """
    active = active_quiz_date(now)
    prev = active - timedelta(days=1)
    q = repo.get_quiz(student_id, prev.isoformat())
    if q and not q.get("is_completed"):
        if q.get("started_at") and now <= q["started_at"] + TIME_LIMIT:
            return prev
        if now < quiz_open_at(active) and now >= quiz_close_at(prev):
            return prev
    return active


def quiz_state(quiz, entry, now: datetime, qdate: Date) -> str:
    if quiz is None:
        if entry and entry.get("needs_quiz") is False:
            return "rest"
        if now >= quiz_close_at(qdate):
            return "lewat"
        return "belum_siap"
    if quiz.get("is_completed"):
        return "selesai"
    started = quiz.get("started_at")
    if started:
        return "dimulai" if now <= started + TIME_LIMIT else "lewat"
    if now >= quiz_close_at(qdate):
        return "lewat"
    if now < quiz_open_at(qdate):
        return "belum_siap"
    return "buka"


def compute_streak(completed: set, rest: set, anchor: Date) -> int:
    """Consecutive completed quizzes ending at the anchor. Rest days don't break the streak."""
    cursor = anchor
    if cursor.isoformat() not in completed and cursor.isoformat() not in rest:
        cursor -= timedelta(days=1)  # today's quiz is still pending
    streak = 0
    for _ in range(400):
        key = cursor.isoformat()
        if key in completed:
            streak += 1
        elif key not in rest:
            break
        cursor -= timedelta(days=1)
    return streak


def streak_for(student_id: str, now: datetime) -> int:
    anchor = active_quiz_date(now)
    quizzes = repo.student_quizzes(student_id, (anchor - timedelta(days=90)).isoformat())
    plan = repo.get_plan(student_id)["days"]
    completed = {q["date"] for q in quizzes if q.get("is_completed")}
    rest = {d for d, e in plan.items() if e.get("needs_quiz") is False}
    return compute_streak(completed, rest, anchor)


def _results(questions: list, answers: list):
    picked = [answers[i] if i < len(answers) else None for i in range(len(questions))]
    results = [
        {
            "question": q["question"],
            "options": q["options"],
            "your_answer": a,
            "correct_answer": q["correct_answer"],
            "explanation": q["explanation"],
            "is_correct": a == q["correct_answer"],
        }
        for q, a in zip(questions, picked)
    ]
    return picked, results


def grade(quiz: dict, answers: list) -> dict:
    picked, results = _results(quiz["questions"], answers)
    return {"answers": picked, "score": sum(r["is_correct"] for r in results), "total": len(results)}


def review_payload(quiz: dict) -> dict:
    _, results = _results(quiz["questions"], quiz.get("answers") or [])
    return {
        "subject": ", ".join(quiz.get("subjects", [])),
        "score": quiz.get("score"),
        "total": quiz.get("total"),
        "results": results,
    }
    
    
def _ratio(score, total) -> float | None:
    """Return score/total, or None when either value is missing or total is zero."""
    if score is None or not total:
        return None
    return score / total


def weak_topics(quizzes: list) -> list[str]:
    counts: dict[str, int] = {}
    for q in quizzes:
        if not q.get("is_completed"):
            continue
        r = _ratio(q.get("score"), q.get("total"))
        if r is None or r >= 0.6:
            continue
        for topic in q.get("topics", []):
            counts[topic] = counts.get(topic, 0) + 1
    return sorted(counts, key=counts.get, reverse=True)[:5]


def preview(entry) -> dict | None:
    if not entry:
        return None
    return {
        "date": entry.get("date"),
        "subjects": entry.get("subjects", []),
        "needs_quiz": entry.get("needs_quiz"),
        "topics": entry.get("topics", []),
        "locked": bool(entry.get("is_preview_locked")),
    }