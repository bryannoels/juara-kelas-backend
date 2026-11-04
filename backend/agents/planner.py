import json
from datetime import date as Date, timedelta
from typing import TypedDict

from langgraph.graph import END, StateGraph

from agents.guardrail import check_plan
from config import MAX_PLAN_ATTEMPTS, PLAN_HORIZON_DAYS, PLANNER_THINKING, active_quiz_date, now_wib
from schemas import StudyPlan
from services import repo
from services.gemini import generate_structured

PLANNER_SYSTEM = """
Kamu adalah agen perencana belajar untuk "Juara Kelas", pelatih kuis harian untuk siswi SMA di Indonesia.
Kamu yang memutuskan seluruh jadwal. Hasilkan TEPAT SATU entri untuk setiap tanggal di horizon_dates.

Aturan keputusan:
- Jika student.is_default_active true, default_subject menjadi dasar jadwal harian saat tidak ada ujian.
- Jika is_default_active false dan tidak ada ujian atau catatan admin yang relevan, needs_quiz = false.
- Ujian: naikkan persiapan mapel saat tanggal ujian makin dekat. Jika beberapa ujian berdekatan, bagi hari di antara mapel itu, prioritaskan ujian terdekat dan mapel dengan nilai lemah. Hari sebelum ujian lebih ringan (review).
- Hasil: skor rendah atau wrong_questions berarti kuis remedial dengan topik yang sama segera. Skor tinggi berarti naikkan tingkat atau pindah topik.
- Kuis terlewat (missed = true): jangan menumpuk beban. Masukkan topik yang terlewat sebagai review ringan.
- admin_notes adalah prioritas tinggi.
- Maksimal 2 mapel per hari. Beban belajar: hafalan 1 menit per soal, hitungan 2,5 menit per soal. Total beban harian maksimal 50 menit (sekitar 50 soal hafalan, atau 20 soal hitungan, atau campuran). Mapel hitungan: matematika, fisika, kimia, akuntansi. Semua mapel lain dianggap hafalan.
- Jumlah soal per hari minimal 15. Hari dengan mapel hafalan berat boleh mendekati 50 soal; hari ujian atau remedial cukup 5 sampai 10 soal.
- book_type: open_book untuk memahami materi baru, closed_book untuk evaluasi setelah review. Jangan closed_book dua hari berturut-turut untuk mapel yang sama.
- Tanggal di locked_dates WAJIB disalin persis (needs_quiz, subjects, book_type, topics, num_questions).
- summary dan rationale ditulis dalam Bahasa Indonesia, singkat dan konkret.
- num_questions WAJIB antara 15 dan 50 untuk setiap hari dengan needs_quiz = true. Angka di bawah 15 dianggap salah.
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
    }
    return {"context": context, "horizon": horizon, "locked": locked, "attempts": 0, "violations": []}


def draft(state: PlanState) -> dict:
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


def guardrail(state: PlanState) -> dict:
    if state.get("error"):
        return {"violations": [f"Format JSON gagal: {state['error']}"]}
    return {"violations": check_plan(state["proposal"], state["horizon"], state["locked"])}


def route_after_guardrail(state: PlanState):
    if not state["violations"]:
        return "persist"
    return "draft" if state["attempts"] < MAX_PLAN_ATTEMPTS else END


def persist(state: PlanState) -> dict:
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