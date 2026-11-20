from typing import Optional

from pydantic import BaseModel, Field


# ---- API bodies ----

class AdminLoginIn(BaseModel):
    password: str


class ExchangeIn(BaseModel):
    token: str = Field(min_length=10)


class SubmitIn(BaseModel):
    answers: list[Optional[str]] = []


class StudentIn(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    email: str
    default_subject: str = ""
    is_default_active: bool = False


class StudentSettingsIn(BaseModel):
    default_subject: Optional[str] = None
    is_default_active: Optional[bool] = None


class ExamIn(BaseModel):
    subject: str = Field(min_length=1, max_length=60)
    date: str
    topics: list[str] = []
    

class ExamUpdateIn(BaseModel):
    subject: Optional[str] = Field(default=None, min_length=1, max_length=60)
    date: Optional[str] = None
    topics: Optional[list[str]] = None


class NoteIn(BaseModel):
    text: str = Field(min_length=3, max_length=2000)


# ---- AI output schemas (Gemini structured output) ----

class QuizQuestion(BaseModel):
    question: str = Field(description="Soal pilihan ganda dalam Bahasa Indonesia. Pakai $...$ untuk rumus.")
    options: list[str] = Field(description="Tepat 4 pilihan jawaban.")
    correct_answer: str = Field(description="Salinan persis salah satu isi options.")
    explanation: str = Field(description="Pembahasan step-by-step yang ramah dan mudah dipahami. Pakai $...$ untuk rumus.")


class DailyQuiz(BaseModel):
    questions: list[QuizQuestion]


class PlannedDay(BaseModel):
    date: str = Field(description="YYYY-MM-DD, harus salah satu dari horizon_dates.")
    needs_quiz: bool
    subjects: list[str] = Field(description="1 atau 2 mapel. Kosong jika needs_quiz false.")
    book_type: str = Field(description="open_book atau closed_book.")
    topics: list[str] = Field(description="1 sampai 3 topik spesifik.")
    num_questions: int = Field(description="Jumlah soal total hari itu, 5 sampai 50. Isi 0 jika needs_quiz false.")
    difficulty: str = Field(description="mudah, sedang, atau sulit.")
    mode: str = Field(description="normal, review, cram, atau rest.")
    rationale: str = Field(description="Satu kalimat singkat Bahasa Indonesia.")


class StudyPlan(BaseModel):
    summary: str = Field(description="2 sampai 3 kalimat Bahasa Indonesia untuk admin.")
    days: list[PlannedDay]