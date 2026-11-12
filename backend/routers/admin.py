import hmac
import time

from fastapi import APIRouter, Depends, HTTPException, Request, File, Form, UploadFile

from agents.planner import PlannerError, run_planner
from config import ADMIN_PASSWORD, ADMIN_TOKEN_SECRET, active_quiz_date, now_wib, quiz_close_at
from schemas import AdminLoginIn, ExamIn, NoteIn, StudentIn, StudentSettingsIn
from security import check_login_rate, create_admin_token, require_admin
from services import quizlogic, repo, materials
from services.quizlogic import parse_date
from cron.dispatcher import JOB_RUNNERS

public = APIRouter(prefix="/admin")
admin = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])

def _iso(value):
    if value is None:
        return None
    return value.isoformat() if hasattr(value, "isoformat") else str(value)

@public.post("/login")
def login(body: AdminLoginIn, request: Request):
    if not ADMIN_PASSWORD or not ADMIN_TOKEN_SECRET:
        raise HTTPException(503, "Login admin belum dikonfigurasi di server.")
    ip = request.client.host if request.client else "unknown"
    ref, recent = check_login_rate(ip)
    if not hmac.compare_digest(body.password.encode(), ADMIN_PASSWORD.encode()):
        ref.set({"failures": recent + [time.time()]})
        raise HTTPException(401, "Password salah.")
    ref.delete()
    return {"status": "success", "token": create_admin_token()}


@admin.get("/students")
def list_students():
    rows = [
        {
            "id": s["id"],
            "name": s.get("name", ""),
            "email": s.get("email", ""),
            "default_subject": s.get("default_subject", ""),
            "is_default_active": bool(s.get("is_default_active", False)),
        }
        for s in repo.list_students()
    ]
    return {"students": rows}


@admin.post("/students")
def create_student(body: StudentIn):
    sid = repo.create_student(body.model_dump())
    return {"status": "success", "id": sid}


@admin.put("/students/{student_id}/settings")
def update_settings(student_id: str, body: StudentSettingsIn):
    if not repo.get_student(student_id):
        raise HTTPException(404, "Siswa tidak ditemukan.")
    fields = body.model_dump(exclude_none=True)
    if fields:
        repo.update_student(student_id, fields)
    return {"status": "success"}


@admin.get("/students/{student_id}/dashboard")
def dashboard(student_id: str):
    student = repo.get_student(student_id)
    if not student:
        raise HTTPException(404, "Siswa tidak ditemukan.")
    now = now_wib()
    active = active_quiz_date(now)
    qdate = quizlogic.current_quiz_date(student_id, now)
    plan = repo.get_plan(student_id)
    quiz = repo.get_quiz(student_id, qdate.isoformat())
    state = quizlogic.quiz_state(quiz, plan["days"].get(qdate.isoformat()), now, qdate)
    quizzes = repo.student_quizzes(student_id, (active.replace(day=1) if False else active).isoformat()[:0] or (active.fromordinal(active.toordinal() - 60)).isoformat())
    subjects = sorted({
        s.strip() for s in
        [student.get("default_subject", "")] + [e.get("subject", "") for e in repo.student_exams(student_id)]
        if s and s.strip()
    })
        
    rows = [
        {
            "date": q["date"],
            "subjects": q.get("subjects", []),
            "book_type": q.get("book_type"),
            "topics": q.get("topics", []),
            "is_locked": bool(q.get("is_locked")),
            "is_completed": bool(q.get("is_completed")),
            "missed": not q.get("is_completed") and q["date"] < active.isoformat(),
            "score": q.get("score"),
            "total": q.get("total"),
            "started_at": _iso(q.get("started_at")),
            "submitted_at": _iso(q.get("submitted_at")),
        }
        for q in quizzes
    ]

    return {
        "student": {
            "id": student["id"],
            "name": student.get("name", ""),
            "email": student.get("email", ""),
            "default_subject": student.get("default_subject", ""),
            "is_default_active": bool(student.get("is_default_active", False)),
            "subjects": subjects,
        },
        "streak": quizlogic.streak_for(student_id, now),
        "tonight": {
            "quiz_date": qdate.isoformat(),
            "state": state,
            "close_at": quiz_close_at(qdate).isoformat(),
        },
        "quizzes": rows,
        "exams": repo.student_exams(student_id),
        "plan": plan,
        "notes": repo.recent_notes(student_id),
        "weak_topics": quizlogic.weak_topics(quizzes),
    }


@admin.post("/students/{student_id}/exams")
def add_exam(student_id: str, body: ExamIn):
    try:
        parse_date(body.date)
    except ValueError:
        raise HTTPException(422, "Format tanggal harus YYYY-MM-DD.")
    repo.add_exam(student_id, body.subject, body.date, body.topics, "admin")
    try:
        run_planner(student_id, "exam_added")
        return {"status": "success", "plan_updated": True}
    except PlannerError as e:
        return {"status": "success", "plan_updated": False, "message": str(e)}


@admin.post("/students/{student_id}/notes")
def add_note(student_id: str, body: NoteIn):
    repo.add_note(student_id, body.text)
    try:
        run_planner(student_id, "admin_note")
        return {"status": "success", "plan_updated": True}
    except PlannerError as e:
        return {"status": "success", "plan_updated": False, "message": str(e)}


@admin.post("/students/{student_id}/replan")
def replan(student_id: str):
    try:
        return {"status": "success", "plan": run_planner(student_id, "manual")}
    except PlannerError as e:
        raise HTTPException(502, f"AI gagal menyusun jadwal: {e}")
    
@admin.post("/jobs/{job}")
def run_job(job: str, quiz_date: str):
    if job not in JOB_RUNNERS:
        raise HTTPException(404, f"Job tidak dikenal: {job}")
    try:
        parse_date(quiz_date)
    except ValueError:
        raise HTTPException(422, "Format tanggal harus YYYY-MM-DD.")
    return {"job": job, "quiz_date": quiz_date, "results": JOB_RUNNERS[job](quiz_date)}


@admin.post("/students/{student_id}/materials")
async def upload_material(student_id: str, subject: str = Form(...), file: UploadFile = File(...)):
    if not repo.get_student(student_id):
        raise HTTPException(404, "Siswa tidak ditemukan.")
    subject = subject.strip()
    if not subject:
        raise HTTPException(422, "Mata pelajaran wajib diisi.")

    data = await file.read()
    file_hash = materials.content_hash(data)
    if repo.material_exists(student_id, subject, file_hash):
        return {"status": "skipped", "message": "File ini sudah pernah diunggah untuk mapel tersebut."}

    try:
        blocks = materials.extract_text(file.filename or "", data)
    except materials.MaterialError as e:
        raise HTTPException(422, str(e))

    chunks = materials.chunk_blocks(blocks)
    if not chunks:
        raise HTTPException(422, "Tidak ada teks yang bisa dipakai dari file ini.")

    vectors = materials.embed_texts([c["text"] for c in chunks], task_type="RETRIEVAL_DOCUMENT")
    for c, v in zip(chunks, vectors):
        c["vector"] = v

    saved = repo.save_material_chunks(student_id, subject, file.filename or "", file_hash, chunks)
    return {"status": "success", "chunks": saved, "message": f"{saved} potongan materi tersimpan."}


@admin.get("/students/{student_id}/materials")
def list_materials(student_id: str):
    return {"files": repo.list_materials(student_id)}


@admin.delete("/students/{student_id}/materials/{file_hash}")
def delete_material(student_id: str, file_hash: str):
    removed = repo.delete_material_file(student_id, file_hash)
    return {"status": "success", "removed": removed}