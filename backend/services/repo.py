from google.cloud.firestore_v1.base_query import FieldFilter

from config import now_wib
from db import db


def quiz_id(student_id: str, date_str: str) -> str:
    return f"{student_id}_{date_str}"


# ---- students ----

def get_student(student_id: str):
    snap = db.collection("students").document(student_id).get()
    return {**snap.to_dict(), "id": snap.id} if snap.exists else None


def list_students():
    return [{**d.to_dict(), "id": d.id} for d in db.collection("students").stream()]


def create_student(data: dict) -> str:
    ref = db.collection("students").document()
    ref.set({**data, "is_active": True, "created_at": now_wib().isoformat()})
    return ref.id


def update_student(student_id: str, fields: dict) -> None:
    db.collection("students").document(student_id).update(fields)


# ---- quizzes ----

def get_quiz(student_id: str, date_str: str):
    snap = db.collection("quizzes").document(quiz_id(student_id, date_str)).get()
    return {**snap.to_dict(), "id": snap.id} if snap.exists else None


def create_quiz(student_id: str, date_str: str, doc: dict) -> None:
    db.collection("quizzes").document(quiz_id(student_id, date_str)).set(doc)


def update_quiz(student_id: str, date_str: str, fields: dict) -> None:
    db.collection("quizzes").document(quiz_id(student_id, date_str)).update(fields)


def student_quizzes(student_id: str, since: str):
    docs = db.collection("quizzes").where(filter=FieldFilter("student_id", "==", student_id)).stream()
    rows = [{**d.to_dict(), "id": d.id} for d in docs]
    return sorted((q for q in rows if q.get("date", "") >= since), key=lambda q: q["date"])


# ---- study plan (one doc per student, days keyed by YYYY-MM-DD) ----

def get_plan(student_id: str) -> dict:
    snap = db.collection("study_plans").document(student_id).get()
    if not snap.exists:
        return {"summary": "", "generated_at": "", "days": {}}
    data = snap.to_dict()
    data.setdefault("days", {})
    return data


def save_plan(student_id: str, summary: str, trigger: str, days: dict) -> None:
    db.collection("study_plans").document(student_id).set({
        "summary": summary,
        "trigger": trigger,
        "generated_at": now_wib().isoformat(),
        "days": days,
    })


def lock_plan_day(student_id: str, date_str: str) -> None:
    plan = get_plan(student_id)
    entry = plan["days"].get(date_str)
    if entry is None or entry.get("is_preview_locked"):
        return
    entry = {**entry, "is_preview_locked": True, "locked_at": now_wib().isoformat()}
    db.collection("study_plans").document(student_id).update({f"days.{date_str}": entry})


# ---- exams ----

def student_exams(student_id: str):
    docs = db.collection("exams").where(filter=FieldFilter("student_id", "==", student_id)).stream()
    return sorted(({**d.to_dict(), "id": d.id} for d in docs), key=lambda e: e.get("date", ""))


def add_exam(student_id: str, subject: str, date_str: str, topics: list[str], created_by: str) -> None:
    db.collection("exams").add({
        "student_id": student_id,
        "subject": subject,
        "date": date_str,
        "topics": topics,
        "created_by": created_by,
        "created_at": now_wib().isoformat(),
    })
    
    
def update_exam(exam_id: str, fields: dict) -> None:
    db.collection("exams").document(exam_id).update({**fields, "updated_at": now_wib().isoformat()})


def get_exam(exam_id: str):
    snap = db.collection("exams").document(exam_id).get()
    return {**snap.to_dict(), "id": snap.id} if snap.exists else None


def delete_exam(exam_id: str) -> None:
    db.collection("exams").document(exam_id).delete()


# ---- admin notes ----

def add_note(student_id: str, text: str) -> None:
    db.collection("admin_notes").add({
        "student_id": student_id,
        "text": text,
        "processed": False,
        "created_at": now_wib().isoformat(),
    })


def unprocessed_notes(student_id: str):
    docs = (
        db.collection("admin_notes")
        .where(filter=FieldFilter("student_id", "==", student_id))
        .where(filter=FieldFilter("processed", "==", False))
        .stream()
    )
    return [{**d.to_dict(), "id": d.id} for d in docs]


def recent_notes(student_id: str, limit: int = 20):
    docs = db.collection("admin_notes").where(filter=FieldFilter("student_id", "==", student_id)).stream()
    rows = [{**d.to_dict(), "id": d.id} for d in docs]
    return sorted(rows, key=lambda n: n.get("created_at", ""), reverse=True)[:limit]


def mark_note_processed(note_id: str) -> None:
    db.collection("admin_notes").document(note_id).update({"processed": True})
    

# ---- materials (extracted text + vectors only, no raw files) ----

def material_exists(student_id: str, subject: str, file_hash: str) -> bool:
    docs = (
        db.collection("materials")
        .where(filter=FieldFilter("student_id", "==", student_id))
        .where(filter=FieldFilter("subject", "==", subject))
        .where(filter=FieldFilter("file_hash", "==", file_hash))
        .limit(1)
        .stream()
    )
    return any(True for _ in docs)


def save_material_chunks(student_id: str, subject: str, file_name: str, file_hash: str, chunks: list[dict]) -> int:
    batch = db.batch()
    for i, c in enumerate(chunks):
        ref = db.collection("materials").document()
        batch.set(ref, {
            "student_id": student_id,
            "subject": subject,
            "file_name": file_name,
            "file_hash": file_hash,
            "location": c["location"],
            "index": i,
            "text": c["text"],
            "vector": c["vector"],
        })
        if (i + 1) % 400 == 0:
            batch.commit()
            batch = db.batch()
    batch.commit()
    return len(chunks)


def list_materials(student_id: str) -> list[dict]:
    docs = db.collection("materials").where(filter=FieldFilter("student_id", "==", student_id)).stream()
    files: dict[str, dict] = {}
    for d in docs:
        m = d.to_dict()
        key = m["file_hash"]
        f = files.setdefault(key, {
            "file_hash": key,
            "file_name": m["file_name"],
            "subject": m["subject"],
            "chunks": 0,
        })
        f["chunks"] += 1
    return sorted(files.values(), key=lambda f: f["file_name"])


def delete_material_file(student_id: str, file_hash: str) -> int:
    docs = list(
        db.collection("materials")
        .where(filter=FieldFilter("student_id", "==", student_id))
        .where(filter=FieldFilter("file_hash", "==", file_hash))
        .stream()
    )
    batch = db.batch()
    for i, d in enumerate(docs):
        batch.delete(d.reference)
        if (i + 1) % 400 == 0:
            batch.commit()
            batch = db.batch()
    batch.commit()
    return len(docs)


def student_chunks(student_id: str, subject: str) -> list[dict]:
    docs = (
        db.collection("materials")
        .where(filter=FieldFilter("student_id", "==", student_id))
        .where(filter=FieldFilter("subject", "==", subject))
        .stream()
    )
    return [d.to_dict() for d in docs]