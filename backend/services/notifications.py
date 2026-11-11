from config import active_quiz_date, now_wib
from services import quizlogic, repo, telegram
from services.insights import summarize

def _analysis_lines(quiz: dict, note) -> list[str]:
    total = quiz.get("total") or 0
    score = quiz.get("score") or 0

    if total and score == total:
        return ["Semua soal benar. Lanjut ke materi berikutnya."]
    if note is None:
        return ["Analisis AI belum tersedia."]

    return [
        f"Pola kesalahan: {note.pola}",
        f"Jenis: {note.jenis_kesalahan.replace('_', ' ')}",
        f"Langkah berikutnya: {note.langkah}",
    ]
    
def notify_submission(student_id: str, quiz_date: str) -> None:
    student = repo.get_student(student_id) or {}
    quiz = repo.get_quiz(student_id, quiz_date)
    if not quiz or not quiz.get("is_completed"):
        return

    name = student.get("name", "Siswa")
    total = quiz.get("total") or 0
    score = quiz.get("score") or 0
    pct = round(100 * score / total) if total else 0
    streak = quizlogic.streak_for(student_id, now_wib())
    note = summarize(name, quiz)

    lines = [
        "✅ Kuis selesai",
        f"Siswa: {name}",
        f"Mapel: {quiz.get('subject', '-')}",
        f"Skor: {score}/{total} ({pct}%)",
        f"Streak: {streak} hari 🔥",
        "",
        *_analysis_lines(quiz, note),
    ]
    telegram.send("\n".join(lines))


def schedule_text(now) -> str:
    key = active_quiz_date(now).isoformat()
    students = [s for s in repo.list_students() if s.get("is_active", True)]
    if not students:
        return "Belum ada siswa terdaftar."

    rows = [f"Jadwal kuis {key}:"]
    for i, s in enumerate(students):
        label = chr(65 + i)  # A, B, C, ...
        name = s.get("name", "Siswa")
        quiz = repo.get_quiz(s["id"], key)

        if quiz:
            subject = quiz.get("subject", "-")
            if quiz.get("is_completed"):
                status = f"selesai {quiz.get('score')}/{quiz.get('total')}"
            else:
                status = "belum dikerjakan"
        else:
            entry = repo.get_plan(s["id"])["days"].get(key, {})
            if entry.get("needs_quiz") is False:
                subject, status = "libur", ""
            elif entry:
                subject, status = ", ".join(entry.get("subjects", [])) or "-", "rencana AI"
            else:
                subject, status = "-", "belum ada rencana"

        suffix = f" ({status})" if status else ""
        rows.append(f"{label} - {name}: {subject}{suffix}")
    return "\n".join(rows)


def status_text(now) -> str:
    rows = ["Status streak:"]
    for s in repo.list_students():
        if not s.get("is_active", True):
            continue
        rows.append(f"- {s.get('name', 'Siswa')}: {quizlogic.streak_for(s['id'], now)} hari")
    return "\n".join(rows) if len(rows) > 1 else "Belum ada siswa terdaftar."