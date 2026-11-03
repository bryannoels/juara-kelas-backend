from config import DAILY_WORKLOAD_MINUTES, MIN_QUESTIONS, MINUTES_PER_Q_HAFALAN, MINUTES_PER_Q_HITUNGAN, MAX_QUESTIONS_TOTAL, is_hitungan

ALLOWED_BOOK = {"open_book", "closed_book"}
LOCKED_FIELDS = ("needs_quiz", "subjects", "book_type", "topics", "num_questions")


def workload_minutes(subjects: list[str], n: int) -> float:
    """Questions are split evenly across subjects; each subject has its own time cost."""
    per_subject = n / len(subjects)
    return sum(
        per_subject * (MINUTES_PER_Q_HITUNGAN if is_hitungan(s) else MINUTES_PER_Q_HAFALAN)
        for s in subjects
    )


def check_plan(proposal: list[dict], horizon: list[str], locked: dict[str, dict]) -> list[str]:
    """Deterministic checks only. Returns violations; an empty list means the plan is accepted."""
    errors: list[str] = []
    dates = [d.get("date") for d in proposal]
    expected = set(horizon)

    if set(dates) != expected:
        if expected - set(dates):
            errors.append(f"Tanggal hilang: {sorted(expected - set(dates))}.")
        if set(dates) - expected:
            errors.append(f"Tanggal di luar rentang: {sorted(set(dates) - expected)}.")
    if len(dates) != len(set(dates)):
        errors.append("Ada tanggal yang muncul lebih dari sekali.")

    by_date = {d.get("date"): d for d in proposal}
    for date in horizon:
        d = by_date.get(date)
        if not d:
            continue
        if d.get("needs_quiz"):
            subjects = d.get("subjects") or []
            n = d.get("num_questions") or 0
            if not 1 <= len(subjects) <= 2:
                errors.append(f"{date}: subjects harus berisi 1 atau 2 mapel.")
            if d.get("book_type") not in ALLOWED_BOOK:
                errors.append(f"{date}: book_type harus open_book atau closed_book.")
            if not MIN_QUESTIONS <= n <= MAX_QUESTIONS_TOTAL:
                errors.append(f"{date}: num_questions harus {MIN_QUESTIONS} sampai {MAX_QUESTIONS_TOTAL}.")
            elif subjects:
                minutes = workload_minutes(subjects, n)
                if minutes > DAILY_WORKLOAD_MINUTES:
                    errors.append(
                        f"{date}: beban {minutes:.0f} menit melebihi batas {DAILY_WORKLOAD_MINUTES} menit. "
                        "Kurangi jumlah soal atau mapel hitungan."
                    )
        elif d.get("num_questions"):
            errors.append(f"{date}: hari tanpa kuis harus num_questions 0.")

    for date, locked_entry in locked.items():
        d = by_date.get(date)
        if d and any(d.get(f) != locked_entry.get(f) for f in LOCKED_FIELDS):
            errors.append(f"{date} sudah terkunci dan tidak boleh diubah.")

    return errors