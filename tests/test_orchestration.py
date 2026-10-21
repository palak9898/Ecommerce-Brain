import pytest
from datetime import date, timedelta
from graph.runner import run_turn

YESTERDAY = (date.today() - timedelta(days=1)).isoformat()


@pytest.mark.integration
def test_diagnostic_cross_domain():
    resp = run_turn("test-thread-1", "Why were sales low yesterday?", YESTERDAY)
    assert resp["root_cause_category"] in ("inventory", "marketing", "support", "mixed", "unknown")


@pytest.mark.integration
def test_followup_action_uses_prior_diagnosis():
    thread_id = "test-thread-2"
    run_turn(thread_id, "Why were sales low yesterday?", YESTERDAY)
    resp = run_turn(thread_id, "Fix the problem.", YESTERDAY)
    assert resp["intent"] == "action"
    assert resp["requires_approval"] is True
    assert len(resp["proposed_actions"]) >= 1


@pytest.mark.integration
def test_memory_question_routes_to_memory_agent():
    resp = run_turn("test-thread-3", "What did we do last time sales dropped like this?", YESTERDAY)
    assert resp["historical_context"] is not None


@pytest.mark.integration
def test_fresh_thread_action_request_diagnoses_first():
    """If user jumps straight to 'fix it' with no prior turn, agents_to_run should not be empty."""
    resp = run_turn("test-thread-4", "Fix the problem with yesterday's sales.", YESTERDAY)
    assert resp["root_cause_category"] != "unknown"