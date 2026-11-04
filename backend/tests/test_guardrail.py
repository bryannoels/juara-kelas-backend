from agents.guardrail import check_plan

H = ["2026-11-01", "2026-11-02"]


def _day(date, **overrides):
    base = {
        "date": date,
        "needs_quiz": True,
        "subjects": ["Matematika"],
        "book_type": "open_book",
        "topics": ["Limit"],
        "num_questions": 15,
    }
    return {**base, **overrides}


def test_valid_plan_passes():
    assert check_plan([_day(H[0]), _day(H[1])], H, {}) == []


def test_locked_day_cannot_change():
    locked = {H[0]: _day(H[0], topics=["Turunan"])}
    errors = check_plan([_day(H[0]), _day(H[1])], H, locked)
    assert any("terkunci" in e for e in errors)


def test_more_than_two_subjects_rejected():
    errors = check_plan([_day(H[0], subjects=["A", "B", "C"]), _day(H[1])], H, {})
    assert errors


def test_missing_date_rejected():
    assert any("hilang" in e for e in check_plan([_day(H[0])], H, {}))
    
def test_workload_over_budget_rejected():
    day = _day(H[0], subjects=["Matematika"], num_questions=50)
    errors = check_plan([day, _day(H[1])], H, {})
    assert any("beban" in e for e in errors)