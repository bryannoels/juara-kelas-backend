import os
import json
import time
import hmac
import hashlib
import base64
import secrets
import smtplib
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional, TypedDict
from zoneinfo import ZoneInfo

import firebase_admin
from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from firebase_admin import credentials, firestore
from google import genai
from google.cloud.firestore_v1.base_query import FieldFilter
from google.genai import types
from langgraph.graph import END, StateGraph
from pydantic import BaseModel, Field

# =============================================================================
# CONFIGURATION
# =============================================================================
load_dotenv()
app = FastAPI(title="Juara Kelas API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prevent initializing multiple times during auto-reloads
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)
db = firestore.client(database_id="juara-kelas")

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
PLANNER_THINKING = os.getenv("PLANNER_THINKING", "low")

TZ = ZoneInfo("Asia/Jakarta")
PLAN_HORIZON_DAYS = 14
WEEKDAYS_ID = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]  # Python weekday(): Mon=0
# Baseline weekly rotation (Sunday first). Only a hint for the planner; override per student
# with a `weekly_subjects` list (7 items, Sunday first) on the students document.
DEFAULT_WEEKLY_SUBJECTS = ["Libur", "Matematika", "Bahasa Inggris", "Fisika", "Kimia", "Biologi", "Sejarah"]

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
ADMIN_TOKEN_SECRET = os.getenv("ADMIN_TOKEN_SECRET", "")
ADMIN_TOKEN_TTL = 12 * 3600
CRON_SECRET = os.getenv("CRON_SECRET", "")


def today_jakarta() -> datetime:
    return datetime.now(TZ)


# =============================================================================
# ADMIN AUTH (password -> signed, expiring bearer token; fails closed if unconfigured)
# =============================================================================
def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload: str) -> str:
    return hmac.new(ADMIN_TOKEN_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()


def create_admin_token() -> str:
    payload = _b64(json.dumps({"role": "admin", "exp": int(time.time()) + ADMIN_TOKEN_TTL}).encode())
    return f"{payload}.{_sign(payload)}"


def verify_admin_token(token: str) -> bool:
    if not ADMIN_TOKEN_SECRET or not token:
        return False
    try:
        payload, signature = token.split(".", 1)
        if not hmac.compare_digest(signature, _sign(payload)):
            return False
        return json.loads(_unb64(payload)).get("exp", 0) > time.time()
    except Exception:
        return False


def _bearer(authorization: Optional[str]) -> str:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return ""


def require_admin(authorization: Optional[str] = Header(default=None)) -> None:
    if not verify_admin_token(_bearer(authorization)):
        raise HTTPException(status_code=401, detail="Sesi admin tidak valid atau sudah habis.")


def require_admin_or_cron(
    authorization: Optional[str] = Header(default=None),
    x_cron_key: Optional[str] = Header(default=None),
) -> None:
    """The 3 AM cron job sends X-Cron-Key; humans send the admin bearer token."""
    if CRON_SECRET and x_cron_key and hmac.compare_digest(x_cron_key, CRON_SECRET):
        return
    require_admin(authorization)


_login_failures: dict[str, list[float]] = {}


def _check_login_rate_limit(ip: str) -> None:
    now = time.time()
    recent = [t for t in _login_failures.get(ip, []) if now - t < 600]
    _login_failures[ip] = recent
    if len(recent) >= 5:
        raise HTTPException(status_code=429, detail="Terlalu banyak percobaan. Coba lagi dalam 10 menit.")


class AdminLoginBody(BaseModel):
    password: str


@app.post("/admin/login")
def admin_login(body: AdminLoginBody, request: Request):
    if not ADMIN_PASSWORD or not ADMIN_TOKEN_SECRET:
        raise HTTPException(status_code=503, detail="Login admin belum dikonfigurasi di server.")
    ip = request.client.host if request.client else "unknown"
    _check_login_rate_limit(ip)
    if not hmac.compare_digest(body.password.encode(), ADMIN_PASSWORD.encode()):
        _login_failures.setdefault(ip, []).append(time.time())
        raise HTTPException(status_code=401, detail="Password salah.")
    _login_failures.pop(ip, None)
    return {"status": "success", "token": create_admin_token(), "expires_in": ADMIN_TOKEN_TTL}


# =============================================================================
# AI SCHEMAS
# =============================================================================
class QuizQuestion(BaseModel):
    question: str = Field(description="Soal pilihan ganda dalam Bahasa Indonesia.")
    options: list[str] = Field(description="Tepat 4 pilihan jawaban.")
    correct_answer: str = Field(description="String persis dari salah satu pilihan jawaban yang benar.")
    explanation: str = Field(description="Penjelasan step-by-step yang asik dan mudah dipahami. Gunakan KaTeX ($...$) untuk rumus matematika.")


class DailyQuiz(BaseModel):
    questions: list[QuizQuestion]


class PlannedDay(BaseModel):
    date: str = Field(description="Tanggal YYYY-MM-DD. Harus salah satu dari horizon_dates.")
    needs_quiz: bool = Field(description="False jika hari itu sebaiknya tanpa kuis (istirahat).")
    subject: str = Field(description="Mata pelajaran hari itu. 'Libur' jika needs_quiz false dan tidak ada mapel.")
    topics: list[str] = Field(description="1-3 topik spesifik untuk kuis hari itu. Kosong jika tanpa kuis.")
    num_questions: int = Field(description="Jumlah soal 3 sampai 5. Isi 0 jika tanpa kuis.")
    difficulty: str = Field(description="mudah, sedang, atau sulit.")
    mode: str = Field(description="normal, review, cram, atau rest.")
    rationale: str = Field(description="Satu kalimat singkat Bahasa Indonesia: kenapa hari ini direncanakan begini.")


class StudyPlan(BaseModel):
    summary: str = Field(description="2-3 kalimat Bahasa Indonesia untuk admin: apa yang berubah dan kenapa.")
    days: list[PlannedDay]


class ExamSchedule(BaseModel):
    subject: str
    date: str  # YYYY-MM-DD


# =============================================================================
# AGENT 1: STUDY-PLAN AGENT (LangGraph) -- the AI decides the whole schedule
# gather_context -> draft_plan -> persist_plan
# =============================================================================
PLANNER_INSTRUCTIONS = """
You are the study-planning agent for "Juara Kelas", a daily quiz coach for an Indonesian SMA student.
You alone decide the schedule. Output one entry for EVERY date in horizon_dates (same date strings, each exactly once).

Use your own judgment on these signals:
- default_subject on each date is the normal weekly rotation. Deviate whenever the data justifies it.
- exams: ramp up preparation for a subject as its exam approaches. When several exams sit close together
  (an overlapping, crammed schedule), split the days between them, prioritising the nearest exam and the
  subjects where recent scores are weak. Prefer lighter review the day before an exam; the exam day itself
  can be a rest day or a quick check for the next exam.
- recent_quizzes: results show strengths and gaps. Low scores or wrong_questions mean a remedial quiz on those
  exact topics should come soon (put them in `topics`). Consistently high scores mean raise difficulty or move on.
  Completed=false on a past date means a missed quiz: the student may be overloaded, so do not pile on.
- needs_quiz may be false for genuine rest days; then mode is "rest" and num_questions is 0.
- One subject per day, 3 to 5 questions, concrete SMA-level topics, difficulty mudah/sedang/sulit,
  mode normal/review/cram/rest.
- If locked_today is set, today's date must keep exactly that subject with needs_quiz true.
- Write `rationale` and `summary` in Bahasa Indonesia. Keep them short and concrete.
""".strip()


class ReplanState(TypedDict):
    student_id: str
    trigger: str  # daily | exam_added | quiz_submitted | manual
    locked_subject: str
    context: dict
    plan: Optional[dict]
    error: str


def _quiz_digest(quiz: dict) -> dict:
    questions = quiz.get("questions", [])
    answers = quiz.get("answers") or []
    wrong = []
    if quiz.get("is_completed") and answers:
        for i, q in enumerate(questions):
            picked = answers[i] if i < len(answers) else None
            if picked != q.get("correct_answer"):
                wrong.append(q.get("question", "")[:160])
    return {
        "date": quiz.get("date"),
        "subject": quiz.get("subject"),
        "completed": bool(quiz.get("is_completed")),
        "score": quiz.get("score"),
        "total": quiz.get("total"),
        "topics": quiz.get("topics", []),
        "wrong_questions": wrong[:4],
    }


def gather_context(state: ReplanState) -> dict:
    student_id = state["student_id"]
    today = today_jakarta().date()
    today_str = today.isoformat()

    student_doc = db.collection("students").document(student_id).get()
    student = student_doc.to_dict() if student_doc.exists else {}
    weekly = student.get("weekly_subjects") or DEFAULT_WEEKLY_SUBJECTS

    horizon = []
    for i in range(PLAN_HORIZON_DAYS):
        d = today + timedelta(days=i)
        horizon.append({
            "date": d.isoformat(),
            "weekday": WEEKDAYS_ID[d.weekday()],
            "default_subject": weekly[(d.weekday() + 1) % 7],
        })

    exams = [e.to_dict() for e in db.collection("exams")
             .where(filter=FieldFilter("student_id", "==", student_id)).stream()]
    exams = sorted((e for e in exams if e.get("date", "") >= today_str), key=lambda e: e["date"])
    exam_list = [{
        "subject": e.get("subject"),
        "date": e["date"],
        "days_until": (datetime.strptime(e["date"], "%Y-%m-%d").date() - today).days,
    } for e in exams]

    since = (today - timedelta(days=21)).isoformat()
    quizzes = [q.to_dict() for q in db.collection("quizzes")
               .where(filter=FieldFilter("student_id", "==", student_id)).stream()]
    quizzes = sorted((q for q in quizzes if q.get("date", "") >= since), key=lambda q: q["date"], reverse=True)

    prev = db.collection("study_plans").document(student_id).get()
    prev_summary = prev.to_dict().get("summary", "") if prev.exists else ""

    return {"context": {
        "today": today_str,
        "horizon_dates": horizon,
        "locked_today": state["locked_subject"] or None,
        "exams": exam_list,
        "recent_quizzes": [_quiz_digest(q) for q in quizzes],
        "previous_plan_summary": prev_summary,
    }}


def draft_plan(state: ReplanState) -> dict:
    prompt = (
        f"Trigger: {state['trigger']}\n\n"
        f"DATA:\n{json.dumps(state['context'], ensure_ascii=False)}"
    )
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=PLANNER_INSTRUCTIONS,
                response_mime_type="application/json",
                response_schema=StudyPlan,
                temperature=0.4,
                max_output_tokens=6000,
                thinking_config=types.ThinkingConfig(thinking_level=PLANNER_THINKING),
            ),
        )
        plan = response.parsed
        if plan is None:
            raise ValueError("Model returned no parseable plan")
        return {"plan": plan.model_dump(), "error": ""}
    except Exception as e:
        print(f"Planner error: {e}")
        return {"plan": None, "error": str(e)}


def persist_plan(state: ReplanState) -> dict:
    valid_dates = {d["date"] for d in state["context"]["horizon_dates"]}
    by_date = {d["date"]: d for d in state["plan"]["days"] if d.get("date") in valid_dates}
    doc = {
        "student_id": state["student_id"],
        "generated_at": today_jakarta().isoformat(),
        "trigger": state["trigger"],
        "summary": state["plan"]["summary"],
        "days": [by_date[k] for k in sorted(by_date)],
    }
    db.collection("study_plans").document(state["student_id"]).set(doc)
    return {"plan": doc}


planner_workflow = StateGraph(ReplanState)
planner_workflow.add_node("gather_context", gather_context)
planner_workflow.add_node("draft_plan", draft_plan)
planner_workflow.add_node("persist_plan", persist_plan)
planner_workflow.set_entry_point("gather_context")
planner_workflow.add_edge("gather_context", "draft_plan")
planner_workflow.add_conditional_edges("draft_plan", lambda s: "persist_plan" if s.get("plan") else END)
planner_workflow.add_edge("persist_plan", END)
planner_graph = planner_workflow.compile()


def run_replan(student_id: str, trigger: str, locked_subject: str = "") -> dict:
    final = planner_graph.invoke({
        "student_id": student_id, "trigger": trigger, "locked_subject": locked_subject,
        "context": {}, "plan": None, "error": "",
    })
    if not final.get("plan"):
        raise RuntimeError(final.get("error") or "Planner AI gagal menyusun jadwal.")
    return final["plan"]


def replan_in_background(student_id: str, trigger: str) -> None:
    try:
        run_replan(student_id, trigger)
    except Exception as e:
        print(f"Background replan failed ({trigger}): {e}")


# =============================================================================
# AGENT 2: DAILY QUIZ AGENT (LangGraph) -- follows today's entry of the AI plan
# check_profile -> plan_today -> generate_node
# =============================================================================
class PlannerState(TypedDict):
    student_id: str
    has_upcoming_exam: bool
    target_subject: str
    quiz_generated: bool
    skip_generation: bool
    date_str: str
    existing_quiz_id: str  # Lacak ID dokumen jika sudah dilock semalam
    today_brief: dict


def check_student_profile(state: PlannerState) -> PlannerState:
    """Node 1: tanggal hari ini + guardrail lock preview."""
    student_id = state["student_id"]
    today_str = today_jakarta().strftime("%Y-%m-%d")

    state["date_str"] = today_str
    state["existing_quiz_id"] = ""
    state["skip_generation"] = False
    state["today_brief"] = {}

    existing = list(db.collection("quizzes")
        .where(filter=FieldFilter("student_id", "==", student_id))
        .where(filter=FieldFilter("date", "==", today_str))
        .limit(1).stream())

    if existing and existing[0].to_dict().get("is_preview_locked", False):
        # Subject sudah dilihat siswa semalam: jangan diganti.
        state["target_subject"] = existing[0].to_dict().get("subject", "Unknown")
        state["existing_quiz_id"] = existing[0].id
    return state


def plan_today_node(state: PlannerState) -> PlannerState:
    """Node 2: AI planner menyusun ulang jadwal, lalu kita ambil rencana hari ini."""
    student_id = state["student_id"]
    locked = state["target_subject"] if state.get("existing_quiz_id") else ""

    try:
        plan = run_replan(student_id, "daily", locked_subject=locked)
    except Exception as e:
        print(f"Daily replan failed, using last stored plan: {e}")
        stored = db.collection("study_plans").document(student_id).get()
        plan = stored.to_dict() if stored.exists else None

    brief = next((d for d in (plan or {}).get("days", []) if d.get("date") == state["date_str"]), None)

    if brief is None:
        # Safety net only: planner AND stored plan unavailable. Keep the daily streak alive.
        student = db.collection("students").document(student_id).get()
        default_subject = student.to_dict().get("default_subject", "Pengetahuan Umum") if student.exists else "Pengetahuan Umum"
        brief = {
            "date": state["date_str"], "needs_quiz": True, "subject": locked or default_subject,
            "topics": [], "num_questions": 3, "difficulty": "sedang", "mode": "normal",
            "rationale": "Planner AI tidak tersedia, memakai mapel default.",
        }
    if locked:
        brief = {**brief, "needs_quiz": True, "subject": locked}

    state["today_brief"] = brief
    state["target_subject"] = brief.get("subject") or state.get("target_subject", "")
    state["has_upcoming_exam"] = brief.get("mode") == "cram"
    state["skip_generation"] = not brief.get("needs_quiz", True)
    return state


def generate_quiz_node(state: PlannerState) -> PlannerState:
    """Node 3: Gemini membuat soal sesuai brief dari planner."""
    student_id = state["student_id"]
    brief = state["today_brief"]
    subject = state["target_subject"]
    count = max(1, min(int(brief.get("num_questions") or 3), 5))
    topics = brief.get("topics") or []

    prompt = (
        f"Buatkan kuis {subject} tingkat SMA. Berikan tepat {count} soal pilihan ganda. "
        + (f"Fokus topik: {', '.join(topics)}. " if topics else "")
        + f"Tingkat kesulitan: {brief.get('difficulty', 'sedang')}. Mode sesi: {brief.get('mode', 'normal')}. "
        + (f"Alasan pemilihan sesi ini: {brief['rationale']} " if brief.get("rationale") else "")
        + "Jelaskan jawaban step-by-step dengan bahasa yang asik, suportif, "
        "dan mudah dipahami untuk anak SMA perempuan di Indonesia. "
        "Jika ada rumus, tulis dengan format KaTeX menggunakan $...$."
    )

    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=DailyQuiz,
                temperature=0.7,
                max_output_tokens=2048,
                thinking_config=types.ThinkingConfig(thinking_level="low"),
            ),
        )
        quiz = response.parsed
        if quiz is None:
            raise ValueError("Model returned no parseable quiz")

        quiz_data = {
            "student_id": student_id,
            "subject": subject,
            "date": state["date_str"],
            "questions": [q.model_dump() for q in quiz.questions],
            "topics": topics,
            "mode": brief.get("mode", "normal"),
            "difficulty": brief.get("difficulty", "sedang"),
            "is_preview_locked": False,  # Buka gemboknya, soal sudah siap!
        }

        existing_id = state.get("existing_quiz_id")
        if existing_id:
            db.collection("quizzes").document(existing_id).set(quiz_data, merge=True)
        else:
            db.collection("quizzes").document().set(quiz_data)

        state["quiz_generated"] = True
    except Exception as e:
        print(f"Graph Generation Error: {e}")
        state["quiz_generated"] = False
    return state


def route_quiz_generation(state: PlannerState):
    if state.get("skip_generation"):
        return END
    return "generate_node"


workflow = StateGraph(PlannerState)
workflow.add_node("check_profile", check_student_profile)
workflow.add_node("plan_today", plan_today_node)
workflow.add_node("generate_node", generate_quiz_node)
workflow.set_entry_point("check_profile")
workflow.add_edge("check_profile", "plan_today")
workflow.add_conditional_edges("plan_today", route_quiz_generation)
workflow.add_edge("generate_node", END)
app_planner = workflow.compile()


# =============================================================================
# EMAIL
# =============================================================================
def send_magic_link_email(student_email: str, student_id: str, target_subject: str):
    sender_email = os.getenv("SENDER_EMAIL")
    sender_password = os.getenv("SENDER_PASSWORD")
    frontend_url = os.getenv("FRONTEND_URL")

    student_doc = db.collection("students").document(student_id).get()
    student_name = student_doc.to_dict().get("name", "Pelajar") if student_doc.exists else "Pelajar"

    magic_token = secrets.token_urlsafe(32)
    db.collection("magic_links").document(magic_token).set({
        "student_id": student_id,
        "created_at": firestore.SERVER_TIMESTAMP,
        "used": False,
    })
    magic_link = f"{frontend_url}/login?token={magic_token}"

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = student_email
    msg["Subject"] = f"Waktunya Quiz {target_subject}! 🚀"

    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; color: #333; padding: 20px;">
            <h2 style="color: #4F46E5;">Hai {student_name}! Kuis {target_subject} kamu sudah siap!</h2>
            <p>Klik tombol di bawah untuk langsung mulai belajar:</p>
            <a href="{magic_link}" style="background-color: #4F46E5; color: white; padding: 12px 24px; text-decoration: none; border-radius: 8px; display: inline-block; font-weight: bold;">Buka Kuis Sekarang</a>
            <p style="margin-top: 20px; font-size: 12px; color: #666;">
                Semangat belajarnya!<br>Juara Kelas AI
            </p>
        </body>
    </html>
    """
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, student_email, msg.as_string())
        return True
    except Exception as e:
        print(f"Failed to send email: {e}")
        return False


def send_reminder_email(student_email: str, student_id: str, subject: str, reminder_type: str):
    sender_email = os.getenv("SENDER_EMAIL")
    sender_password = os.getenv("SENDER_PASSWORD")
    frontend_url = os.getenv("FRONTEND_URL")

    student_doc = db.collection("students").document(student_id).get()
    student_name = student_doc.to_dict().get("name", "Pelajar") if student_doc.exists else "Pelajar"

    magic_token = secrets.token_urlsafe(32)
    db.collection("magic_links").document(magic_token).set({
        "student_id": student_id,
        "created_at": firestore.SERVER_TIMESTAMP,
        "used": False,
    })
    magic_link = f"{frontend_url}/login?token={magic_token}"

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = student_email

    if reminder_type == "midnight":
        msg["Subject"] = "🚨 1 Jam Lagi! Streak kamu dalam bahaya!"
        body = f"Gawat {student_name}! Kuis {subject} hari ini belum dikerjakan. Ayo buruan selesaikan sebelum jam 1 pagi biar streak kamu gak hilang!"
    else:
        msg["Subject"] = "Panggilan Belajar! 📢 Kuis hari ini nungguin nih."
        body = f"Malam {student_name}! Jangan lupa kuis {subject} kamu belum diselesaikan. Yuk kerjain sekarang mumpung lagi santai."

    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; color: #333; padding: 20px;">
            <h2 style="color: #E11D48;">{msg['Subject']}</h2>
            <p>{body}</p>
            <a href="{magic_link}" style="background-color: #E11D48; color: white; padding: 12px 24px; text-decoration: none; border-radius: 8px; display: inline-block; font-weight: bold; margin-top: 10px;">Selamatkan Streak Saya</a>
        </body>
    </html>
    """
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender_email, sender_password)
            server.sendmail(sender_email, student_email, msg.as_string())
        return True
    except Exception as e:
        print(f"Reminder failed: {e}")
        return False


# =============================================================================
# ENDPOINTS: cron / admin (protected)
# =============================================================================
@app.post("/generate-quiz/{student_id}", dependencies=[Depends(require_admin_or_cron)])
def generate_quiz(student_id: str):
    initial_state = {
        "student_id": student_id,
        "has_upcoming_exam": False,
        "target_subject": "",
        "quiz_generated": False,
        "skip_generation": False,
        "date_str": "",
        "existing_quiz_id": "",
        "today_brief": {},
    }
    final_state = app_planner.invoke(initial_state)

    if final_state.get("skip_generation"):
        return {
            "status": "skipped",
            "message": f"AI planner menjadwalkan hari istirahat ({final_state['today_brief'].get('rationale', '')}).",
            "graph_state": final_state,
        }

    if not final_state.get("quiz_generated"):
        raise HTTPException(status_code=502, detail="LangGraph failed to generate the quiz.")

    student_doc = db.collection("students").document(student_id).get()
    if student_doc.exists:
        student_email = student_doc.to_dict().get("email")
        if student_email:
            send_magic_link_email(student_email, student_id, final_state["target_subject"])

    return {
        "status": "success",
        "message": f"Autonomous Agent created/updated quiz for: {final_state['target_subject']} and email dispatched!",
        "graph_state": final_state,
    }


@app.post("/remind-student/{student_id}", dependencies=[Depends(require_admin_or_cron)])
def remind_student(student_id: str, reminder_type: str = "evening"):
    today_str = today_jakarta().strftime("%Y-%m-%d")

    quizzes = list(db.collection("quizzes")
        .where(filter=FieldFilter("student_id", "==", student_id))
        .where(filter=FieldFilter("date", "==", today_str))
        .limit(1).stream())

    if not quizzes:
        return {"status": "skipped", "message": "Tidak ada kuis hari ini."}

    quiz_doc = quizzes[0].to_dict()
    if quiz_doc.get("is_completed", False):
        return {"status": "skipped", "message": "Kuis sudah dikerjakan. Tidak perlu reminder!"}

    student_ref = db.collection("students").document(student_id).get()
    if student_ref.exists:
        student_email = student_ref.to_dict().get("email")
        if student_email:
            subject = quiz_doc.get("subject", "Pelajaran")
            send_reminder_email(student_email, student_id, subject, reminder_type)
            return {"status": "success", "message": f"Reminder '{reminder_type}' berhasil dikirim!"}

    raise HTTPException(status_code=404, detail="Student email not found.")


@app.post("/students/{student_id}/exams", dependencies=[Depends(require_admin)])
def add_exam(student_id: str, exam: ExamSchedule):
    try:
        datetime.strptime(exam.date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=422, detail="Format tanggal harus YYYY-MM-DD.")

    db.collection("exams").add({
        "student_id": student_id,
        "subject": exam.subject,
        "date": exam.date,
        "created_at": firestore.SERVER_TIMESTAMP,
    })

    # The exam is saved either way; the AI re-plan is best-effort.
    plan_updated = True
    try:
        run_replan(student_id, "exam_added")
    except Exception as e:
        print(f"Replan after exam failed: {e}")
        plan_updated = False

    return {
        "status": "success",
        "message": f"Ujian {exam.subject} dijadwalkan pada {exam.date}!",
        "plan_updated": plan_updated,
    }


@app.post("/admin/students/{student_id}/replan", dependencies=[Depends(require_admin)])
def replan_student(student_id: str):
    try:
        plan = run_replan(student_id, "manual")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI gagal menyusun jadwal: {e}")
    return {"status": "success", "plan": plan}


def compute_streak(quizzes: list[dict], today) -> int:
    done = {q.get("date") for q in quizzes if q.get("is_completed")}
    cursor = today if today.isoformat() in done else today - timedelta(days=1)
    streak = 0
    while cursor.isoformat() in done:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


@app.get("/student-progress/{student_id}", dependencies=[Depends(require_admin)])
def get_student_progress(student_id: str):
    quizzes = [q.to_dict() for q in db.collection("quizzes")
               .where(filter=FieldFilter("student_id", "==", student_id)).stream()]
    quizzes.sort(key=lambda x: x.get("date", ""), reverse=True)

    exams = [e.to_dict() for e in db.collection("exams")
             .where(filter=FieldFilter("student_id", "==", student_id)).stream()]
    exams.sort(key=lambda x: x.get("date", ""))

    plan_doc = db.collection("study_plans").document(student_id).get()

    return {
        "status": "success",
        "streak": compute_streak(quizzes, today_jakarta().date()),
        "recent_quizzes": [{
            "date": q.get("date"),
            "subject": q.get("subject"),
            "is_completed": bool(q.get("is_completed")),
            "score": q.get("score"),
            "total": q.get("total"),
            "mode": q.get("mode"),
        } for q in quizzes[:120]],
        "upcoming_exams": [{"subject": e.get("subject"), "date": e.get("date")} for e in exams],
        "plan": plan_doc.to_dict() if plan_doc.exists else None,
    }


# =============================================================================
# ENDPOINTS: student (magic link)
# =============================================================================
@app.get("/verify-token/{token}")
def verify_token(token: str):
    doc_ref = db.collection("magic_links").document(token)
    doc = doc_ref.get()

    if not doc.exists:
        raise HTTPException(status_code=404, detail="Link tidak valid atau kadaluarsa.")

    data = doc.to_dict()
    if data.get("used"):
        raise HTTPException(status_code=400, detail="Link ini sudah digunakan sebelumnya.")

    doc_ref.update({"used": True})
    return {"status": "success", "student_id": data.get("student_id")}


@app.get("/daily-quiz/{student_id}")
def get_daily_quiz(student_id: str):
    today_str = today_jakarta().strftime("%Y-%m-%d")

    quizzes = list(db.collection("quizzes")
        .where(filter=FieldFilter("student_id", "==", student_id))
        .where(filter=FieldFilter("date", "==", today_str))
        .limit(1).stream())

    if not quizzes:
        raise HTTPException(status_code=404, detail="Belum ada kuis hari ini.")

    quiz_data = quizzes[0].to_dict()
    quiz_data["id"] = quizzes[0].id
    return {"status": "success", "quiz": quiz_data}


class SubmitQuizBody(BaseModel):
    answers: list[Optional[str]]  # one entry per question, null = unanswered


@app.post("/submit-quiz/{quiz_id}")
def submit_quiz(quiz_id: str, body: SubmitQuizBody, background_tasks: BackgroundTasks):
    ref = db.collection("quizzes").document(quiz_id)
    snap = ref.get()
    if not snap.exists:
        raise HTTPException(status_code=404, detail="Kuis tidak ditemukan.")
    quiz = snap.to_dict()

    if quiz.get("is_completed"):  # idempotent: never re-grade
        return {"status": "success", "message": "Kuis sudah dikumpulkan.",
                "score": quiz.get("score"), "total": quiz.get("total"), "answers": quiz.get("answers", [])}

    questions = quiz.get("questions", [])
    answers = [body.answers[i] if i < len(body.answers) else None for i in range(len(questions))]
    score = sum(1 for q, a in zip(questions, answers) if a == q.get("correct_answer"))

    ref.update({
        "is_completed": True,
        "completed_at": firestore.SERVER_TIMESTAMP,
        "answers": answers,
        "score": score,
        "total": len(questions),
    })

    # The planner sees the fresh result and rewrites the schedule without making the student wait.
    background_tasks.add_task(replan_in_background, quiz.get("student_id"), "quiz_submitted")

    return {"status": "success", "message": "Mantap! Kuis selesai.",
            "score": score, "total": len(questions), "answers": answers}
