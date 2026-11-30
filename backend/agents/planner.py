import json
from datetime import date as Date, timedelta
from typing import TypedDict

from langgraph.graph import END, StateGraph

from agents.guardrail import check_plan
from config import MAX_PLAN_ATTEMPTS, PLAN_HORIZON_DAYS, PLANNER_THINKING, active_quiz_date, now_wib
from schemas import StudyPlan

PLANNER_SYSTEM = """
Kamu adalah agen perencana belajar untuk "Juara Kelas", pelatih kuis harian untuk siswi SMA di Indonesia.
Kamu yang memutuskan seluruh jadwal. Hasilkan TEPAT SATU entri untuk setiap tanggal di horizon_dates.

Aturan keputusan:
- PRIORITAS UJIAN: Jika masih ada ujian pada atau setelah tanggal kuis, jadwal harus berfokus pada mapel yang memiliki ujian setelah tanggal kuis. Aturan ini berlaku meskipun ujian masih berminggu-minggu atau berbulan-bulan lagi.
- Selama masih ada ujian mendatang, JANGAN menjadwalkan default_subject atau mapel yang tidak memiliki ujian mendatang. Jangan membuat default subject sebagai jalur belajar paralel.
- Mulai persiapan ujian sejak dini. Prioritaskan ujian dengan tanggal paling dekat; jika beberapa ujian berdekatan, bagi jadwal di antara mapel-mapel ujian tersebut dan pertimbangkan nilai yang lemah.
- Pada tanggal ujian, semua mapel yang diujikan pada tanggal tersebut DILARANG muncul dalam kuis. Kuis pada hari itu hanya boleh mempersiapkan ujian setelah tanggal tersebut, dengan 5-10 soal.
- Jika tanggal kuis adalah hari ujian terakhir dan tidak ada ujian setelahnya, needs_quiz = false. Jangan membuat kuis untuk mapel yang sedang diujikan dan jangan mengaktifkan default_subject pada hari itu.
- Setelah tidak ada ujian pada atau setelah tanggal kuis, default_subject boleh digunakan kembali hanya jika student.is_default_active true. Jika tidak aktif dan tidak ada catatan admin yang relevan, needs_quiz = false.
- Hasil kuis: skor rendah atau wrong_questions berarti kuis remedial dengan topik yang sama segera. Skor tinggi berarti naikkan tingkat atau pindah topik, selama tidak bertentangan dengan prioritas ujian.
- Kuis terlewat (missed = true): jangan menumpuk beban. Masukkan topik yang terlewat sebagai review ringan, selama tidak bertentangan dengan prioritas ujian.
- admin_notes adalah prioritas tinggi hanya jika tidak bertentangan dengan aturan prioritas ujian.
- Maksimal 2 mapel per hari. Beban belajar: hafalan 1 menit per soal, hitungan 2,5 menit per soal. Total beban harian maksimal 50 menit (sekitar 50 soal hafalan, atau 20 soal hitungan, atau campuran). Mapel hitungan: matematika, fisika, kimia, akuntansi. Semua mapel lain dianggap hafalan.
- Jumlah soal per hari minimal 5. Hari dengan mapel hafalan berat boleh mendekati 50 soal; hari ujian atau remedial cukup 5 sampai 10 soal.
- book_type: open_book untuk memahami materi baru, closed_book untuk evaluasi setelah review. Jangan closed_book dua hari berturut-turut untuk mapel yang sama.
- Tanggal di locked_dates WAJIB disalin persis (needs_quiz, subjects, book_type, topics, num_questions).
- summary dan rationale ditulis dalam Bahasa Indonesia, singkat dan konkret.
- num_questions WAJIB antara 5 dan 50 untuk setiap hari dengan needs_quiz = true. Angka di bawah 5 dianggap salah.
""".strip()


class PlannerError(RuntimeError):
    pass


class PlanState(TypedDict, total=False):
    student_id: str
    trigger: str
    context: dict
    horizon: list
    locked: dict
    proposal: list
    summary: str
    violations: list
    attempts: int
    error: str
    result: dict


def _digest(quiz: dict, today_str: str) -> dict:
    answers = quiz.get("answers") or []
    wrong = []
    if quiz.get("is_completed"):
        for i, q in enumerate(quiz.get("questions", [])):
            picked = answers[i] if i < len(answers) else None
            if picked != q["correct_answer"]:
                wrong.append(q["question"][:160])
    return {
        "date": quiz["date"],
        "subjects": quiz.get("subjects", []),
        "book_type": quiz.get("book_type"),
        "completed": bool(quiz.get("is_completed")),
        "missed": not quiz.get("is_completed") and quiz["date"] < today_str,
        "score": quiz.get("score"),
        "total": quiz.get("total"),
        "topics": quiz.get("topics", []),
        "wrong_questions": wrong[:4],
    }


def gather(state: PlanState) -> dict:
    from services import repo
    
    sid = state["student_id"]
    now = now_wib()
    start = active_quiz_date(now)
    horizon = [(start + timedelta(days=i)).isoformat() for i in range(PLAN_HORIZON_DAYS)]
    since = (start - timedelta(days=21)).isoformat()

    student = repo.get_student(sid) or {}
    plan = repo.get_plan(sid)
    quizzes = repo.student_quizzes(sid, since)
    today_str = now.date().isoformat()

    # Locked = preview locked by completion/cutoff, or quiz already generated for that day.
    locked = {d: e for d, e in plan["days"].items() if e.get("is_preview_locked") and d in horizon}
    for q in quizzes:
        if q.get("is_locked") and q["date"] in horizon and q["date"] in plan["days"]:
            locked[q["date"]] = plan["days"][q["date"]]

    exams = [
        {
            "subject": e["subject"],
            "date": e["date"],
            "topics": e.get("topics", []),
            "days_until": (Date.fromisoformat(e["date"]) - start).days,
        }
        for e in repo.student_exams(sid)
        if e.get("date", "") >= start.isoformat()
    ]
    exams.sort(key=lambda e: (e["date"], e["subject"].casefold()))

    exam_subjects_by_date = {}
    for exam in exams:
        exam_subjects_by_date.setdefault(exam["date"], []).append(
            exam["subject"]
        )

    exam_subjects_by_date = {
        exam_date: sorted(set(subjects), key=str.casefold)
        for exam_date, subjects in exam_subjects_by_date.items()
    }

    ordered_exam_dates = sorted(exam_subjects_by_date)

    next_exam_by_date = {}
    for quiz_date in horizon:
        next_date = next(
            (d for d in ordered_exam_dates if d > quiz_date),
            None,
        )
        next_exam_by_date[quiz_date] = (
            {
                "date": next_date,
                "subjects": exam_subjects_by_date[next_date],
            }
            if next_date
            else None
        )

    exam_focus_by_date = {}
    for quiz_date in horizon:
        same_day_subjects = exam_subjects_by_date.get(quiz_date, [])
        future_exams = [e for e in exams if e["date"] > quiz_date]
        remaining_exams = [e for e in exams if e["date"] >= quiz_date]
        eligible_subjects = sorted(
            {e["subject"] for e in future_exams},
            key=str.casefold,
        )
        exam_focus_by_date[quiz_date] = {
            "has_exam_on_or_after_date": bool(remaining_exams),
            "same_day_exam_subjects": same_day_subjects,
            "eligible_subjects": eligible_subjects,
            "default_subject_allowed": not remaining_exams,
            "next_exam": next_exam_by_date[quiz_date],
        }

    context = {
        "today": today_str,
        "horizon_dates": horizon,
        "student": {
            "default_subject": student.get("default_subject", ""),
            "is_default_active": bool(student.get("is_default_active", False)),
        },
        "exams": exams,
        "recent_quizzes": [_digest(q, today_str) for q in quizzes],
        "admin_notes": [n["text"] for n in repo.unprocessed_notes(sid)],
        "previous_summary": plan.get("summary", ""),
        "locked_dates": sorted(locked),
        "exam_subjects_by_date": exam_subjects_by_date,
        "next_exam_by_date": next_exam_by_date,
        "exam_focus_by_date": exam_focus_by_date,
    }
    return {"context": context, "horizon": horizon, "locked": locked, "attempts": 0, "violations": []}


def draft(state: PlanState) -> dict:
    from services.gemini import generate_structured
    
    feedback = ""
    if state.get("violations"):
        feedback = "\nPERBAIKI: rencana sebelumnya melanggar aturan berikut. Buat ulang seluruh rencana:\n- " + "\n- ".join(state["violations"])
    prompt = f"Trigger: {state['trigger']}\n\nDATA:\n{json.dumps(state['context'], ensure_ascii=False)}{feedback}"
    attempts = state.get("attempts", 0) + 1
    try:
        plan = generate_structured(
            prompt, PLANNER_SYSTEM, StudyPlan,
            temperature=0.4, max_tokens=8000, thinking=PLANNER_THINKING,
        )
        # Locked days are always replaced by their stored values, never trusted from the model.
        proposal = [
            state["locked"].get(d.date, d.model_dump()) for d in plan.days
        ]
        return {"proposal": proposal, "summary": plan.summary, "attempts": attempts, "error": ""}
    except Exception as e:
        return {"proposal": [], "summary": "", "attempts": attempts, "error": str(e)}
    

def _normalize_subject(subject: str) -> str:
    return " ".join(str(subject).casefold().split())


def _exam_day_violations(
    proposal: list,
    exams: list,
    locked: dict,
) -> list[str]:
    exam_subjects_by_date: dict[str, dict[str, str]] = {}

    for exam in exams:
        exam_date = exam["date"]
        subject = str(exam["subject"]).strip()

        exam_subjects_by_date.setdefault(exam_date, {})[
            _normalize_subject(subject)
        ] = subject

    violations = []

    for entry in proposal:
        exam_date = entry.get("date")

        # Existing locked days must remain unchanged.
        if exam_date in locked:
            continue

        if not entry.get("needs_quiz"):
            continue

        exam_subjects = exam_subjects_by_date.get(exam_date, {})
        if not exam_subjects:
            continue

        conflicts = {
            exam_subjects[_normalize_subject(subject)]
            for subject in (entry.get("subjects") or [])
            if _normalize_subject(subject) in exam_subjects
        }

        if conflicts:
            violations.append(
                f"{exam_date}: Kuis tidak boleh mencakup mapel "
                f"{', '.join(sorted(conflicts))} karena ujian berlangsung "
                "pada tanggal tersebut. Persiapan mapel ujian harus selesai "
                "paling lambat H-1. Gunakan review untuk ujian berikutnya."
            )

    return violations


def _exam_focus_violations(
    proposal: list,
    exams: list,
    locked: dict,
    default_subject: str,
) -> list[str]:
    """Enforce exam-only scheduling while any exam remains on/after a quiz date."""
    violations = []

    for entry in proposal:
        quiz_date = entry.get("date")
        if quiz_date in locked:
            continue

        remaining_exams = [
            exam for exam in exams
            if exam["date"] >= quiz_date
        ]
        if not remaining_exams:
            # All exams have passed; default-subject scheduling is permitted
            # by the prompt only when the student's preference is enabled.
            continue

        future_exams = [
            exam for exam in exams
            if exam["date"] > quiz_date
        ]

        if not future_exams:
            if entry.get("needs_quiz"):
                violations.append(
                    f"{quiz_date}: Ini adalah hari ujian terakhir dan tidak "
                    "ada ujian setelahnya. Tetapkan needs_quiz=false."
                )
            continue

        if not entry.get("needs_quiz"):
            violations.append(
                f"{quiz_date}: Masih ada ujian mendatang. Tetapkan "
                "needs_quiz=true dan jadwalkan kuis untuk persiapan ujian."
            )
            continue

        eligible_subjects = {
            _normalize_subject(exam["subject"])
            for exam in future_exams
        }
        same_day_subjects = {
            _normalize_subject(exam["subject"])
            for exam in exams
            if exam["date"] == quiz_date
        }

        invalid_subjects = sorted({
            str(subject)
            for subject in (entry.get("subjects") or [])
            if (
                _normalize_subject(subject) not in eligible_subjects
                or _normalize_subject(subject) in same_day_subjects
            )
        })

        if invalid_subjects:
            allowed = sorted(
                {exam["subject"] for exam in future_exams},
                key=str.casefold,
            )
            violations.append(
                f"{quiz_date}: Selama masih ada ujian mendatang, kuis hanya "
                "boleh berisi mapel dengan ujian setelah tanggal ini. "
                "Mapel ujian pada hari ini juga dilarang. Mapel tidak valid: "
                f"{', '.join(invalid_subjects)}. Mapel ujian mendatang yang "
                f"diperbolehkan: {', '.join(allowed)}. Jangan gunakan "
                f"default_subject ({default_subject or 'tidak diatur'})."
            )

    return violations


def guardrail(state: PlanState) -> dict:
    if state.get("error"):
        return {"violations": [f"Format JSON gagal: {state['error']}"]}

    violations = check_plan(
        state["proposal"],
        state["horizon"],
        state["locked"],
    )

    exams = state["context"].get("exams", [])
    violations.extend(
        _exam_day_violations(
            state["proposal"],
            exams,
            state["locked"],
        )
    )
    student = state["context"].get("student", {})
    violations.extend(
        _exam_focus_violations(
            state["proposal"],
            exams,
            state["locked"],
            student.get("default_subject", ""),
        )
    )

    return {"violations": violations}


def route_after_guardrail(state: PlanState):
    if not state["violations"]:
        return "persist"
    return "draft" if state["attempts"] < MAX_PLAN_ATTEMPTS else END


def persist(state: PlanState) -> dict:
    from services import repo
    
    sid = state["student_id"]
    stored = repo.get_plan(sid)["days"]
    horizon = set(state["horizon"])

    days = {d: e for d, e in stored.items() if d not in horizon}  # keep history
    for entry in state["proposal"]:
        d = entry["date"]
        if d in state["locked"]:
            days[d] = state["locked"][d]  # locked entries are copied, never rewritten
        else:
            prev = stored.get(d, {})
            days[d] = {
                **entry,
                "is_preview_locked": bool(prev.get("is_preview_locked")),
                "locked_at": prev.get("locked_at"),
            }

    repo.save_plan(sid, state["summary"], state["trigger"], days)
    for note in repo.unprocessed_notes(sid):
        repo.mark_note_processed(note["id"])
    return {"result": {"summary": state["summary"], "days": days}}


_workflow = StateGraph(PlanState)
_workflow.add_node("gather", gather)
_workflow.add_node("draft", draft)
_workflow.add_node("guardrail", guardrail)
_workflow.add_node("persist", persist)
_workflow.set_entry_point("gather")
_workflow.add_edge("gather", "draft")
_workflow.add_edge("draft", "guardrail")
_workflow.add_conditional_edges("guardrail", route_after_guardrail, {"persist": "persist", "draft": "draft", END: END})
_workflow.add_edge("persist", END)
_graph = _workflow.compile()


def run_planner(student_id: str, trigger: str) -> dict:
    final = _graph.invoke({"student_id": student_id, "trigger": trigger})
    if not final.get("result"):
        raise PlannerError("; ".join(final.get("violations") or ["Planner gagal menyusun jadwal."]))
    return final["result"]


def run_planner_safe(student_id: str, trigger: str) -> None:
    """For background tasks. Failures are logged and the previous plan stays in place."""
    try:
        run_planner(student_id, trigger)
    except Exception as e:
        print(f"[planner] {trigger} failed for {student_id}: {e}")