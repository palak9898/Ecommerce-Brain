import pytest
from eval.dataset import EVAL_CASES

CASES_BY_ID = {c["id"]: c for c in EVAL_CASES}


@pytest.mark.integration
@pytest.mark.parametrize("case_id", [c["id"] for c in EVAL_CASES])
def test_regression_case(case_id, eval_results):
    case = CASES_BY_ID[case_id]
    response = eval_results[case_id]

    assert response["intent"] == case["expected_intent"], (
        f"{case_id}: expected intent={case['expected_intent']}, got {response['intent']}"
    )

    expected_subset = set(case.get("expected_agents_subset") or [])
    actual_agents = set(response.get("agents_invoked", []))
    if expected_subset:
        missing = expected_subset - actual_agents
        assert not missing, f"{case_id}: missing expected agents {missing}, got {actual_agents}"

    expected_causes = case.get("expected_root_cause_category")
    if expected_causes:
        assert response["root_cause_category"] in expected_causes, (
            f"{case_id}: expected root_cause_category in {expected_causes}, got {response['root_cause_category']}"
        )

    expected_incident = case.get("expected_most_similar_incident")
    if expected_incident:
        hc = response.get("historical_context") or {}
        assert hc.get("most_similar_incident_id") == expected_incident, (
            f"{case_id}: expected most_similar_incident={expected_incident}, got {hc.get('most_similar_incident_id')}"
        )