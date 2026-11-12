from datetime import datetime
import random

from config import (
    MAX_QUESTIONS_TOTAL,
    MIN_QUESTIONS,
    QUESTIONS_PER_CALL,
    now_wib,
    RETRIEVAL_TOP_K,
)
from schemas import DailyQuiz
from services import repo, materials
from services.gemini import generate_structured

QUIZ_SYSTEM = """
Kamu membuat kuis pilihan ganda untuk siswi SMA di Indonesia (kurikulum Merdeka/2013). Bahasa Indonesia yang ramah dan suportif.
- Tepat 4 pilihan per soal. correct_answer harus salinan persis salah satu pilihan.
- Setiap soal berbeda. Jangan mengulang soal yang sudah dibuat.
- explanation: langkah demi langkah, singkat, enak dibaca. Pakai $...$ untuk rumus.
- open_book: soal boleh membutuhkan pemahaman konsep, fokus memahami.
- closed_book: soal murni evaluasi, tanpa petunjuk, fokus mengukur kemampuan.
- Mapel hafalan (biologi, sejarah, geografi, ekonomi): soal singkat, mencakup banyak materi.
- Mapel hitungan (matematika, fisika, kimia, akuntansi): soal berbobot, lengkap dengan langkah hitung.
- Jangan menyapa pembaca atau siswa dengan nama, sapaan, atau salam (misalnya "Hai", "Halo", "Selamat"). Langsung ke soal dan pembahasan.
- Jika soal membutuhkan tokoh, gunakan nama netral seperti Tokoh A atau Tokoh B. Jangan memakai nama siswa.
""".strip()


def _build_prompt(subjects, k, topics, entry, avoid_stems) -> str:
    split = f"Bagi {k} soal rata antar mapel." if len(subjects) > 1 else ""
    avoid = ""
    if avoid_stems:
        avoid = "\nJangan membuat soal yang mirip dengan ini:\n- " + "\n- ".join(avoid_stems[-30:])
    return (
        f"Mapel: {' dan '.join(subjects)}. Buat tepat {k} soal. {split}\n"
        f"Topik: {', '.join(topics) if topics else 'bebas sesuai mapel'}.\n"
        f"Tipe: {entry.get('book_type')}. Tingkat: {entry.get('difficulty')}. Mode: {entry.get('mode')}.\n"
        f"Alasan sesi ini: {entry.get('rationale', '')}"
        f"{avoid}"
    )
    
def _shuffled(q: dict) -> dict:
    """Randomise option order. correct_answer stays as text, so grading still matches by value."""
    if len(set(q["options"])) != len(q["options"]):
        raise ValueError("Pilihan jawaban duplikat pada satu soal.")
    if q["correct_answer"] not in q["options"]:
        raise ValueError("Kunci jawaban tidak ada di pilihan.")
    options = list(q["options"])
    random.SystemRandom().shuffle(options)
    return {**q, "options": options}

def _retrieve_context(student_id: str, subjects: list[str], topics: list[str]) -> str:
    """Return the most relevant uploaded chunks for these subjects, or '' if none exist."""
    chunks_all: list[dict] = []
    for subject in subjects:
        chunks_all.extend(repo.student_chunks(student_id, subject))
    if not chunks_all:
        return ""

    query_text = " ".join(subjects + topics) or " ".join(subjects)
    query_vec = materials.embed_texts([query_text], task_type="RETRIEVAL_QUERY")[0]

    scored = sorted(
        chunks_all,
        key=lambda c: materials.cosine(query_vec, c.get("vector", [])),
        reverse=True,
    )[:RETRIEVAL_TOP_K]
    return "\n\n".join(f"[{c['subject']} - {c['file_name']} - {c['location']}]\n{c['text']}" for c in scored)

def generate_quiz(student_id: str, quiz_date: str) -> str:
    if repo.get_quiz(student_id, quiz_date):
        return "exists"
    entry = repo.get_plan(student_id)["days"].get(quiz_date)
    if not entry:
        return "no_plan"
    if not entry.get("needs_quiz"):
        return "rest"

    n = max(MIN_QUESTIONS, min(MAX_QUESTIONS_TOTAL, int(entry.get("num_questions") or MIN_QUESTIONS)))
    subjects = entry.get("subjects") or []
    topics = entry.get("topics") or []

    context = _retrieve_context(student_id, subjects, topics)

    questions: list[dict] = []
    remaining = n
    while remaining > 0:
        k = min(QUESTIONS_PER_CALL, remaining)
        prompt = _build_prompt(subjects, k, topics, entry, [q["question"][:120] for q in questions])
        if context:
            prompt += (
                "\n\nSUMBER MATERI DARI GURU (buat soal hanya dari materi ini, jangan keluar dari isinya):\n"
                + context
            )
        chunk = generate_structured(
            prompt, QUIZ_SYSTEM, DailyQuiz,
            temperature=0.7, max_tokens=8000, thinking="low",
        )
        got = [_shuffled(q.model_dump()) for q in chunk.questions][:k]
        if len(got) < k:
            raise ValueError(f"Model hanya menghasilkan {len(got)} dari {k} soal pada satu batch.")
        questions.extend(got)
        remaining -= k

    repo.create_quiz(student_id, quiz_date, {
        "student_id": student_id,
        "date": quiz_date,
        "subjects": subjects,
        "subject": ", ".join(subjects),
        "book_type": entry.get("book_type"),
        "topics": topics,
        "difficulty": entry.get("difficulty"),
        "mode": entry.get("mode"),
        "questions": questions,
        "total": len(questions),
        "is_locked": True,
        "is_opened": False,
        "is_completed": False,
        "email_sent_at": None,
        "started_at": None,
        "submitted_at": None,
        "missed_at": None,
        "answers": None,
        "score": None,
        "created_at": now_wib().isoformat(),
    })
    return "created"