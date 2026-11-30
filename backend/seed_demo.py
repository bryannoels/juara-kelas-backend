
from datetime import timedelta

from config import DEMO_STUDENT_ID, now_wib
from db import db
from services import repo, quizlogic

if not DEMO_STUDENT_ID:
    raise RuntimeError("DEMO_STUDENT_ID is missing.")

student = repo.get_student(DEMO_STUDENT_ID)
if not student:
    raise RuntimeError("Demo student not found.")

today = now_wib().date()

questions = [
    {
        "question": "What is 15% of 200?",
        "options": ["20", "25", "30", "35"],
        "correct_answer": "30",
        "explanation": "15% × 200 = 30.",
    },
    {
        "question": "Solve: 3x + 5 = 20.",
        "options": ["3", "5", "7", "8"],
        "correct_answer": "5",
        "explanation": "3x = 15, therefore x = 5.",
    },
    {
        "question": "What is the square root of 144?",
        "options": ["10", "11", "12", "14"],
        "correct_answer": "12",
        "explanation": "12 × 12 = 144.",
    },
    {
        "question": "What is 2/3 of 90?",
        "options": ["30", "45", "60", "75"],
        "correct_answer": "60",
        "explanation": "90 × 2/3 = 60.",
    },
    {
        "question": "What is the area of a rectangle measuring 8 cm × 5 cm?",
        "options": ["13 cm²", "26 cm²", "40 cm²", "80 cm²"],
        "correct_answer": "40 cm²",
        "explanation": "Area = length × width = 8 × 5 = 40 cm².",
    },
]

answers = ["30", "3", "12", "60", "40 cm²"]

for days_ago in (3, 2, 1):
    quiz_date = (today - timedelta(days=days_ago)).isoformat()
    grade = quizlogic.grade({"questions": questions}, answers)

    repo.create_quiz(DEMO_STUDENT_ID, quiz_date, {
        "student_id": DEMO_STUDENT_ID,
        "date": quiz_date,
        "subjects": ["Matematika"],
        "topics": [
            "Persentase",
            "Persamaan linear",
            "Akar kuadrat",
            "Pecahan",
            "Bangun datar",
        ],
        "questions": questions,
        "answers": grade["answers"],
        "score": grade["score"],
        "total": grade["total"],
        "is_completed": True,
        "started_at": now_wib().isoformat(),
        "completed_at": now_wib().isoformat(),
    })

plan = repo.get_plan(DEMO_STUDENT_ID)
days = plan.get("days", {})

for days_ago in (3, 2, 1):
    d = (today - timedelta(days=days_ago)).isoformat()
    days[d] = {
        "date": d,
        "subjects": ["Matematika"],
        "topics": ["Latihan Matematika"],
        "needs_quiz": True,
        "is_preview_locked": False,
    }

repo.save_plan(
    DEMO_STUDENT_ID,
    "Rencana belajar demo Matematika.",
    "demo_seed",
    days,
)

exam_ref = db.collection("exams").document(
    f"demo_{DEMO_STUDENT_ID}"
)
exam_ref.set({
    "student_id": DEMO_STUDENT_ID,
    "subject": "Matematika",
    "date": (today + timedelta(days=7)).isoformat(),
    "topics": [
        "Persentase",
        "Persamaan linear",
        "Pecahan",
        "Bangun datar",
    ],
    "created_by": "demo",
    "created_at": now_wib().isoformat(),
})

print(f"Demo data seeded for {student.get('name', 'Demo Student')}")
print("3 completed quizzes, study history and 1 upcoming exam.")
