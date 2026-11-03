import json

from pydantic import BaseModel, Field

from services.gemini import generate_structured

INSIGHT_SYSTEM = """
Kamu menganalisis hasil kuis siswi SMA untuk admin (orang tua atau guru).
Bahasa Indonesia, singkat, konkret, dan tidak menyalahkan siswa.

Tugasmu mencari POLA dari soal yang salah, bukan merangkum skor.
- pola: satu kalimat yang menyebut topik atau konsep tempat kesalahan berkumpul. Sebut konsepnya, jangan nomor soal.
- jenis_kesalahan: pilih tepat satu dari "konsep" (belum paham materi), "hitungan" (paham tapi salah hitung atau teliti), "membaca_soal" (salah menangkap maksud soal), atau "campuran".
- langkah: satu langkah belajar yang spesifik dan bisa dikerjakan besok, misalnya "ulangi definisi X lalu kerjakan 3 soal serupa". Jangan tulis "lebih teliti".
- Jika kuis tclosed_book, kesalahan lebih menunjukkan celah ingatan. Jika open_book, kesalahan lebih menunjukkan celah pemahaman. Sebutkan ini di langkah bila relevan.
""".strip()


class PerformanceNote(BaseModel):
    pola: str = Field(description="Satu kalimat: pola kesalahan dan konsep yang terkait.")
    jenis_kesalahan: str = Field(description="konsep, hitungan, membaca_soal, atau campuran.")
    langkah: str = Field(description="Satu langkah belajar yang konkret untuk besok.")


def summarize(student_name: str, quiz: dict) -> PerformanceNote | None:
    questions = quiz.get("questions", [])
    answers = quiz.get("answers") or []

    if quiz.get("score") == quiz.get("total"):
        return None  # perfect score: no AI call, handled by the caller

    wrong = [
        {
            "soal": q["question"][:200],
            "jawaban_siswa": a,
            "kunci": q["correct_answer"],
        }
        for q, a in zip(questions, answers)
        if a != q["correct_answer"]
    ][:15]

    prompt = (
        f"Mapel: {quiz.get('subject')}. Tipe: {quiz.get('book_type')}. "
        f"Topik kuis: {', '.join(quiz.get('topics', [])) or '-'}. "
        f"Skor: {quiz.get('score')}/{quiz.get('total')}.\n"
        f"Soal yang salah (jawaban siswa vs kunci):\n"
        f"{json.dumps(wrong, ensure_ascii=False)}"
    )
    try:
        return generate_structured(
            prompt, INSIGHT_SYSTEM, PerformanceNote,
            temperature=0.2, max_tokens=600, thinking="low",
        )
    except Exception as e:
        print(f"[insight] {e}")
        return None