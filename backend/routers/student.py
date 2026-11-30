from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from pydantic import BaseModel

from agents.planner import run_planner_safe
from config import DEMO_STUDENT_ID, TIME_LIMIT, SUBMIT_VIA_QUEUE, active_quiz_date, now_wib, quiz_close_at, quiz_open_at
from db import db, sha
from schemas import ExchangeIn, ExamIn, SubmitIn
from security import create_student_session, require_student
from services import quizlogic, repo
from services.notifications import notify_submission
from services.queue import publish_submitted
from services.gemini import generate_text

router = APIRouter()

class ExplainMistakeIn(BaseModel):
    quiz_date: str
    question_index: int

@router.post("/auth/exchange")
def exchange(body: ExchangeIn, response: Response):
    snap = db.collection("magic_links").document(sha(body.token)).get()

    if not snap.exists:
        raise HTTPException(404, "Link tidak valid.")

    link = snap.to_dict()

    if link.get("expires_at") is None or link["expires_at"] <= now_wib():
        raise HTTPException(410, "Link sudah kedaluwarsa.")

    student = repo.get_student(link["student_id"])

    if not student:
        raise HTTPException(404, "Siswa tidak ditemukan.")

    session_token = create_student_session(response, student["id"])

    return {
        "status": "success",
        "name": student.get("name", ""),
        "token": session_token,
    }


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


@router.get("/me/history")
def history(student_id: str = Depends(require_student)):
    """Past quizzes with scores. Completed and missed, never today's open quiz."""
    now = now_wib()
    active = active_quiz_date(now)
    since = (active - timedelta(days=60)).isoformat()
    rows = []
    for q in repo.student_quizzes(student_id, since):
        if q["date"] >= active.isoformat() and not q.get("is_completed"):
            continue  # the active quiz is still in progress
        rows.append({
            "date": q["date"],
            "subjects": q.get("subjects", []),
            "book_type": q.get("book_type"),
            "is_completed": bool(q.get("is_completed")),
            "missed": not q.get("is_completed") and q["date"] < active.isoformat(),
            "score": q.get("score"),
            "total": q.get("total"),
        })
    return {"history": list(reversed(rows))}


@router.get("/me/history/{quiz_date}")
def history_detail(quiz_date: str, student_id: str = Depends(require_student)):
    """Full review for a past quiz: questions, the student's answers, and explanations."""
    try:
        d = quizlogic.parse_date(quiz_date)
    except ValueError:
        raise HTTPException(422, "Format tanggal harus YYYY-MM-DD.")
    if d >= active_quiz_date(now_wib()):
        raise HTTPException(403, "Pembahasan tersedia setelah kuis selesai.")
    quiz = repo.get_quiz(student_id, quiz_date)
    if not quiz:
        raise HTTPException(404, "Kuis tidak ditemukan.")
    answers = quiz.get("answers") or [None] * len(quiz["questions"])
    results = [
        {
            "question": q["question"],
            "options": q["options"],
            "your_answer": answers[i] if i < len(answers) else None,
            "correct_answer": q["correct_answer"],
            "explanation": q["explanation"],
            "is_correct": answers[i] == q["correct_answer"] if i < len(answers) and answers[i] else False,
            "answered": bool(answers[i]) if i < len(answers) else False,
        }
        for i, q in enumerate(quiz["questions"])
    ]
    return {
        "date": quiz_date,
        "subjects": quiz.get("subjects", []),
        "is_completed": bool(quiz.get("is_completed")),
        "score": quiz.get("score"),
        "total": quiz.get("total"),
        "results": results,
    }


@router.get("/me/calendar")
def calendar(student_id: str = Depends(require_student)):
    """Exams and past quiz results only. Planned and locked future quizzes are never returned."""
    now = now_wib()
    active = active_quiz_date(now)
    since = (active - timedelta(days=60)).isoformat()
    quizzes = {q["date"]: q for q in repo.student_quizzes(student_id, since)}
    days = {}
    for d, q in quizzes.items():
        if d >= active.isoformat() and not q.get("is_completed"):
            continue
        days[d] = {
            "status": "selesai" if q.get("is_completed") else "terlewat",
            "subjects": q.get("subjects", []),
            "score": q.get("score"),
            "total": q.get("total"),
        }
    exams = [
        {"id": e["id"], "subject": e["subject"], "date": e["date"], "topics": e.get("topics", [])}
        for e in repo.student_exams(student_id)
        if e.get("date", "") >= since
    ]
    return {"days": days, "exams": exams}


class ExamTopicsIn(BaseModel):
    topics: list[str] = []


@router.put("/me/exams/{exam_id}/topics")
def update_my_exam_topics(exam_id: str, body: ExamTopicsIn, background: BackgroundTasks,
                          student_id: str = Depends(require_student)):
    exam = repo.get_exam(exam_id)
    if not exam or exam.get("student_id") != student_id:
        raise HTTPException(404, "Ujian tidak ditemukan.")
    topics = [t.strip()[:80] for t in body.topics if t.strip()][:15]
    repo.update_exam(exam_id, {"topics": topics})
    background.add_task(run_planner_safe, student_id, "exam_topics_updated")
    return {"status": "success", "topics": topics}

@router.post("/auth/demo")
def demo_login(response: Response):
    if not DEMO_STUDENT_ID:
        raise HTTPException(503, "Demo belum dikonfigurasi.")

    student = repo.get_student(DEMO_STUDENT_ID)

    if not student:
        raise HTTPException(404, "Akun demo tidak ditemukan.")

    session_token = create_student_session(response, student["id"])

    return {
        "status": "success",
        "name": student.get("name", "Demo Student"),
        "token": session_token,
    }
    
@router.post("/me/ai/explain")
def explain_mistake(
    body: ExplainMistakeIn,
    student_id: str = Depends(require_student),
):
    from datetime import date

    try:
        date.fromisoformat(body.quiz_date)
    except ValueError:
        raise HTTPException(400, "Tanggal kuis tidak valid.")

    if body.question_index < 0:
        raise HTTPException(400, "Nomor soal tidak valid.")

    quiz = repo.get_quiz(student_id, body.quiz_date)

    if not quiz or not quiz.get("is_completed"):
        raise HTTPException(404, "Riwayat kuis tidak ditemukan.")

    results = quizlogic.review_payload(quiz).get("results", [])

    if body.question_index >= len(results):
        raise HTTPException(404, "Soal tidak ditemukan.")

    result = results[body.question_index]

    if result.get("is_correct"):
        raise HTTPException(400, "Penjelasan hanya tersedia untuk jawaban salah.")

    prompt = f"""
Soal: {result['question']}
Pilihan: {" | ".join(result.get("options", []))}
Jawaban siswa: {result.get("your_answer") or "(tidak dijawab)"}
Jawaban benar: {result['correct_answer']}

Jelaskan kesalahan siswa, langkah penyelesaian yang benar,
dan tips singkat agar tidak mengulangi kesalahan.
"""

    try:
        explanation = generate_text(
            prompt,
            "Kamu tutor akademik yang ramah. Jawab dalam Bahasa Indonesia "
            "dengan penjelasan singkat dan bertahap.",
        )
        return {"text": explanation, "path": "Cloud"}
    except Exception:
        raise HTTPException(502, "AI sedang tidak tersedia.")