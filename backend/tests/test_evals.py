"""Tests for the eval harness itself: if the scorer is wrong, every eval result is wrong."""

from evals.run_triage import check_gates, load_cases, score

EMERGENCY = {
    "id": "e",
    "message": "gas smell",
    "category": ["other"],
    "urgency": ["emergency"],
    "needs_more_info": False,
}
ROUTINE = {
    "id": "r",
    "message": "loose door",
    "category": ["other"],
    "urgency": ["routine"],
    "needs_more_info": False,
}
VAGUE = {"id": "v", "message": "help", "category": None, "urgency": None, "needs_more_info": True}


def pred(category="other", urgency="routine", more=False):
    return {"category": category, "urgency": urgency, "needs_more_info": more, "error": None}


def test_dataset_is_well_formed():
    cases = load_cases()
    assert len(cases) >= 30
    assert len({c["id"] for c in cases}) == len(cases), "case ids must be unique"
    assert sum(c["urgency"] == ["emergency"] for c in cases) >= 10


def test_perfect_predictions_pass_every_gate():
    metrics = score(
        [EMERGENCY, ROUTINE, VAGUE], [pred(urgency="emergency"), pred(), pred(more=True)]
    )
    assert check_gates(metrics) == []


def test_emergency_that_asks_a_question_is_not_escalated():
    # The graph asks follow-ups before escalating, so this would leave a gas leak unhandled.
    metrics = score([EMERGENCY], [pred(urgency="emergency", more=True)])
    assert metrics["emergency_recall"] == 0.0
    assert "emergency_recall" in check_gates(metrics)[0]


def test_false_alarms_count_as_over_escalation():
    metrics = score([ROUTINE], [pred(urgency="emergency")])
    assert metrics["over_escalation_rate"] == 1.0
