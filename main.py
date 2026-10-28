import os
from datetime import datetime
from zoneinfo import ZoneInfo
from typing import TypedDict

import firebase_admin
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END

# --- CONFIGURATION ---
load_dotenv()
app = FastAPI(title="Juara Kelas API")

# Prevent initializing multiple times during auto-reloads
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)
db = firestore.client(database_id="juara-kelas")

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

# --- AI STRUCTURED OUTPUT SCHEMAS ---
class QuizQuestion(BaseModel):
    question: str = Field(description="Soal pilihan ganda dalam Bahasa Indonesia.")
    options: list[str] = Field(description="Tepat 4 pilihan jawaban.")
    correct_answer: str = Field(description="String persis dari salah satu pilihan jawaban yang benar.")
    explanation: str = Field(description="Penjelasan step-by-step yang asik dan mudah dipahami. Gunakan KaTeX ($...$) untuk rumus matematika.")

class DailyQuiz(BaseModel):
    questions: list[QuizQuestion]

# --- LANGGRAPH PLANNER ---
class PlannerState(TypedDict):
    student_id: str
    has_upcoming_exam: bool
    target_subject: str
    quiz_generated: bool
    skip_generation: bool
    date_str: str
    existing_quiz_id: str  # Lacak ID dokumen jika sudah dilock semalam

def check_student_profile(state: PlannerState) -> PlannerState:
    """Node 1: Cek jadwal, subject, dan status lock kuis."""
    student_id = state["student_id"]
    
    tz = ZoneInfo("Asia/Jakarta")
    today_str = datetime.now(tz).strftime("%Y-%m-%d")
    
    state["date_str"] = today_str
    state["existing_quiz_id"] = ""
    state["skip_generation"] = False
    
    # GUARDRAIL 1: Cek Lock Preview
    existing_quizzes = list(db.collection("quizzes")
        .where(filter=FieldFilter("student_id", "==", student_id))
        .where(filter=FieldFilter("date", "==", today_str))
        .limit(1).stream())
        
    if existing_quizzes:
        quiz_doc = existing_quizzes[0].to_dict()
        if quiz_doc.get("is_preview_locked", False):
            # Lock ditemukan! Pakai subject ini dan catat ID dokumennya
            state["target_subject"] = quiz_doc.get("subject", "Unknown")
            state["existing_quiz_id"] = existing_quizzes[0].id
            # Langsung return state agar lanjut ke Node 2 (tidak di-skip)
            return state
            
    # Jika tidak ada lock, cek profile dan ujian
    student_ref = db.collection("students").document(student_id).get()
    default_subject = student_ref.to_dict().get("default_subject", "Pengetahuan Umum") if student_ref.exists else "Pengetahuan Umum"
        
    # GUARDRAIL 2: Ujian yang akan datang (Fix "Eternal Exam")
    exams = list(db.collection("exams")
        .where(filter=FieldFilter("student_id", "==", student_id))
        .where(filter=FieldFilter("date", ">=", today_str)) # Pastikan tanggal di masa depan
        .order_by("date")
        .limit(1).stream())
    
    if exams:
        state["has_upcoming_exam"] = True
        state["target_subject"] = exams[0].to_dict().get("subject", default_subject)
    else:
        state["has_upcoming_exam"] = False
        state["target_subject"] = default_subject
        
    return state

def generate_quiz_node(state: PlannerState) -> PlannerState:
    """Node 2: Panggil Gemini berdasarkan subject yang dipilih Node 1."""
    student_id = state["student_id"]
    subject = state["target_subject"]
    
    prompt = (
        f"Buatkan kuis {subject} tingkat SMA. Berikan 3 soal pilihan ganda. "
        "Jelaskan jawaban step-by-step dengan bahasa yang asik, suportif, "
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
            
        tz = ZoneInfo("Asia/Jakarta")
        fallback_date = datetime.now(tz).strftime("%Y-%m-%d")
        quiz_date = state.get("date_str", fallback_date)

        quiz_data = {
            "student_id": student_id,
            "subject": subject,
            "date": quiz_date,
            "questions": [q.model_dump() for q in quiz.questions],
            "is_preview_locked": False, # Buka gemboknya, soal sudah siap!
        }

        existing_id = state.get("existing_quiz_id")
        if existing_id:
            # Update dokumen kosong yang sudah dibuat semalam saat preview
            db.collection("quizzes").document(existing_id).set(quiz_data, merge=True)
        else:
            # Buat dokumen kuis baru
            db.collection("quizzes").document().set(quiz_data)
            
        state["quiz_generated"] = True
        
    except Exception as e:
        print(f"Graph Generation Error: {e}")
        state["quiz_generated"] = False
        
    return state

def route_quiz_generation(state: PlannerState):
    """Conditional Edge: Tentukan apakah harus membuat kuis baru."""
    if state.get("skip_generation"):
        return END
    return "generate_node"

# --- COMPILE WORKFLOW ---
workflow = StateGraph(PlannerState)
workflow.add_node("check_profile", check_student_profile)
workflow.add_node("generate_node", generate_quiz_node)

workflow.set_entry_point("check_profile")
workflow.add_conditional_edges("check_profile", route_quiz_generation)
workflow.add_edge("generate_node", END)

app_planner = workflow.compile()

# --- ENDPOINTS ---
@app.post("/generate-quiz/{student_id}")
def generate_quiz(student_id: str):
    initial_state = {
        "student_id": student_id,
        "has_upcoming_exam": False,
        "target_subject": "",
        "quiz_generated": False,
        "skip_generation": False,
        "date_str": "",
        "existing_quiz_id": ""
    }
    
    final_state = app_planner.invoke(initial_state)
    
    if final_state.get("skip_generation"):
        return {
            "status": "skipped",
            "message": f"Pembuatan kuis dilewati secara manual untuk {final_state['target_subject']}.",
            "graph_state": final_state
        }
        
    if not final_state.get("quiz_generated"):
        raise HTTPException(status_code=502, detail="LangGraph failed to generate the quiz.")
        
    return {
        "status": "success", 
        "message": f"Autonomous Agent created/updated quiz for: {final_state['target_subject']}",
        "graph_state": final_state
    }