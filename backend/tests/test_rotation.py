from agents.planner import _rotation_violations, _suggest_rotation

HORIZON = [f"2026-01-{d:02d}" for d in range(1, 15)]
EXAMS = [
    {"subject": "A", "date": "2026-01-03"},
    {"subject": "B", "date": "2026-01-05"},
    {"subject": "C", "date": "2026-01-08"},
    {"subject": "D", "date": "2026-01-11"},
    {"subject": "E", "date": "2026-01-14"},
    {"subject": "F", "date": "2026-02-01"},
    {"subject": "G", "date": "2026-02-02"},
]


def _proposal(suggestion):
    return [
        {"date": d, "needs_quiz": bool(suggestion[d]), "subjects": suggestion[d], "num_questions": 10 if suggestion[d] else 0}
        for d in HORIZON
    ]


def test_suggestion_spreads_subjects_across_all_exams():
    suggestion = _suggest_rotation(HORIZON, EXAMS, {})
    used = {s for subs in suggestion.values() for s in subs}
    assert used == {"A", "B", "C", "D", "E", "F", "G"}
    assert all(len(subs) <= 2 for subs in suggestion.values())


def test_suggestion_passes_rotation_check():
    suggestion = _suggest_rotation(HORIZON, EXAMS, {})
    assert _rotation_violations(_proposal(suggestion), EXAMS, {}, HORIZON) == []


def test_two_nearest_only_is_rejected():
    suggestion = {d: ["A", "B"] for d in HORIZON}
    violations = _rotation_violations(_proposal(suggestion), EXAMS, {}, HORIZON)
    assert any("F" in v for v in violations)


def test_exam_day_quiz_is_rejected():
    from agents.planner import _exam_day_violations

    proposal = [{"date": "2026-01-03", "needs_quiz": True, "subjects": ["X"], "num_questions": 8}]
    violations = _exam_day_violations(proposal, EXAMS, {})
    assert any("2026-01-03" in v for v in violations)


def test_exam_day_has_no_suggested_quiz():
    suggestion = _suggest_rotation(HORIZON, EXAMS, {})
    assert suggestion["2026-01-03"] == []
    assert suggestion["2026-01-05"] == []
