from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from pydantic import BaseModel

from agents.planner import run_planner_safe
from config import TIME_LIMIT, SUBMIT_VIA_QUEUE, active_quiz_date, now_wib, quiz_close_at, quiz_open_at
from db import db, sha
from schemas import ExchangeIn, ExamIn, SubmitIn
from security import create_student_session, require_student
from services import quizlogic, repo
from services.notifications import notify_submission
from services.queue import publish_submitted

router = APIRouter()


@router.post("/auth/exchange")
def exchange(body: ExchangeIn, response: Response):
    snap = db.collection("magic_links").document(sha(body.token)).get()
    if not snap.exists:
        raise HTTPException(404, "Link tidak valid.")
    link = snap.to_dict()
    if link["expires_at"] <= now_wib():
        raise HTTPException(410, "Link sudah kedaluwarsa.")
    student = repo.get_student(link["student_id"])
    if not student:
        raise HTTPException(404, "Siswa tidak ditemukan.")

    session_token = create_student_session(response, student["id"])

    quiz = repo.get_quiz(student["id"], link["quiz_date"])
    if quiz and not quiz.get("is_opened"):
        repo.update_quiz(student["id"], link["quiz_date"], {"is_opened": True})
    return {"status": "success", "name": student.get("name", ""), "token": session_token}


@router.get("/me/home")
def home(student_id: str = Depends(require_student)):
    now = now_wib()
    student = repo.get_student(student_id) or {}
    qdate = quizlogic.current_quiz_date(student_id, now)
    qkey = qdate.isoformat()
    plan = repo.get_plan(student_id)["days"]
    quiz = repo.get_quiz(student_id, qkey)
    entry = plan.get(qkey)
    state = quizlogic.quiz_state(quiz, entry, now, qdate)
    src = quiz or entry or {}

    return {
        "name": student.get("name", ""),
        "streak": quizlogic.streak_for(student_id, now),
        "tonight": {
            "quiz_date": qkey,
            "state": state,
            "subjects": src.get("subjects", []),
            "book_type": src.get("book_type"),
            "topics": src.get("topics", []),
            "num_questions": src.get("num_questions") or src.get("total"),
            "open_at": quiz_open_at(qdate).isoformat(),
            "close_at": quiz_close_at(qdate).isoformat(),
            "deadline": (quiz["started_at"] + TIME_LIMIT).isoformat() if quiz and quiz.get("started_at") else None,
        },
        "tomorrow": quizlogic.preview(plan.get((qdate + timedelta(days=1)).isoformat())),
        "exams": [e for e in repo.student_exams(student_id) if e.get("date", "") >= now.date().isoformat()],
    }


@router.post("/me/quiz/start")
def start_quiz(student_id: str = Depends(require_student)):
    now = now_wib()
    qdate = quizlogic.current_quiz_date(student_id, now)
    quiz = repo.get_quiz(student_id, qdate.isoformat())
    state = quizlogic.quiz_state(quiz, None, now, qdate)

    if state == "lewat":
        raise HTTPException(410, "Kuis sudah lewat. Streak direset dan AI menyusun ulang rencana.")
    if state == "selesai":
        raise HTTPException(409, "Kuis sudah dikumpulkan.")
    if state not in ("buka", "dimulai"):
        raise HTTPException(403, "Kuis belum dibuka.")

    if quiz.get("started_at") is None:
        repo.update_quiz(student_id, qdate.isoformat(), {"started_at": now})
        quiz["started_at"] = now

    return {
        "subjects": quiz.get("subjects", []),
        "book_type": quiz.get("book_type"),
        "topics": quiz.get("topics", []),
        "deadline": (quiz["started_at"] + TIME_LIMIT).isoformat(),
        "questions": [{"question": q["question"], "options": q["options"]} for q in quiz["questions"]],
    }


@router.post("/me/quiz/submit")
def submit_quiz(body: SubmitIn, background: BackgroundTasks, student_id: str = Depends(require_student)):
    now = now_wib()
    qdate = quizlogic.current_quiz_date(student_id, now)
    qkey = qdate.isoformat()
    quiz = repo.get_quiz(student_id, qkey)
    if not quiz:
        raise HTTPException(404, "Kuis tidak ditemukan.")
    if quiz.get("is_completed"):
        return quizlogic.review_payload(quiz)  # idempotent: never re-grade

    started = quiz.get("started_at")
    if started is None:
        if quizlogic.quiz_state(quiz, None, now, qdate) != "buka":
            raise HTTPException(403, "Kuis tidak bisa dikumpulkan sekarang.")
        started = now
    elif now > started + TIME_LIMIT:
        raise HTTPException(410, "Waktu 60 menit sudah habis.")

    graded = quizlogic.grade(quiz, body.answers)
    repo.update_quiz(student_id, qkey, {
        "is_completed": True,
        "started_at": started,
        "submitted_at": now,
        "answers": graded["answers"],
        "score": graded["score"],
        "total": graded["total"],
    })

    next_key = (qdate + timedelta(days=1)).isoformat()
    repo.lock_plan_day(student_id, next_key)
    if SUBMIT_VIA_QUEUE:
        publish_submitted(student_id, qkey)
    else:
        background.add_task(run_planner_safe, student_id, "quiz_submitted")
        background.add_task(notify_submission, student_id, qkey)

    review = quizlogic.review_payload({**quiz, **graded, "is_completed": True})
    return {
        **review,
        "streak": quizlogic.streak_for(student_id, now),
        "tomorrow": quizlogic.preview(repo.get_plan(student_id)["days"].get(next_key)),
    }


@router.get("/me/quiz/review")
def review(student_id: str = Depends(require_student)):
    now = now_wib()
    active = active_quiz_date(now)
    for d in (active, active - timedelta(days=1)):
        quiz = repo.get_quiz(student_id, d.isoformat())
        if quiz and quiz.get("is_completed"):
            next_key = (d + timedelta(days=1)).isoformat()
            return {
                **quizlogic.review_payload(quiz),
                "streak": quizlogic.streak_for(student_id, now),
                "tomorrow": quizlogic.preview(repo.get_plan(student_id)["days"].get(next_key)),
            }
    raise HTTPException(404, "Belum ada hasil kuis untuk ditampilkan.")


class ExamOut(BaseModel):
    status: str
    message: str


@router.post("/me/exams", response_model=ExamOut)
def add_my_exam(body: ExamIn, background: BackgroundTasks, student_id: str = Depends(require_student)):
    try:
        exam_date = quizlogic.parse_date(body.date)
    except ValueError:
        raise HTTPException(422, "Format tanggal harus YYYY-MM-DD.")
    if exam_date < now_wib().date():
        raise HTTPException(422, "Tanggal ujian sudah lewat.")
    repo.add_exam(student_id, body.subject, body.date, body.topics, "student")
    background.add_task(run_planner_safe, student_id, "exam_added")
    return {"status": "success", "message": "Ujian tersimpan. AI menyusun ulang jadwal di latar belakang."}