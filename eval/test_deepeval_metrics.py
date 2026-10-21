import pytest
from deepeval import assert_test
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from deepeval.metrics import GEval, HallucinationMetric

from eval.dataset import EVAL_CASES

CASES_BY_ID = {c["id"]: c for c in EVAL_CASES}

correctness_metric = GEval(
    name="Factual Correctness",
    criteria=("Determine if the 'actual output' root-cause summary correctly reflects the key facts in the "
              "'expected output' ground truth, even if phrased differently. Penalize missing or contradictory facts."),
    evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT, LLMTestCaseParams.EXPECTED_OUTPUT],
    threshold=0.6,
)


@pytest.mark.integration
@pytest.mark.parametrize("case_id", [c["id"] for c in EVAL_CASES])
def test_factual_correctness(case_id, eval_results):
    case = CASES_BY_ID[case_id]
    response = eval_results[case_id]
    test_case = LLMTestCase(
        input=case["question"], actual_output=response["root_cause_summary"], expected_output=case["ground_truth"],
    )
    assert_test(test_case, [correctness_metric])


@pytest.mark.integration
@pytest.mark.parametrize("case_id", [c["id"] for c in EVAL_CASES if c["category"] != "action_oriented"])
def test_groundedness(case_id, eval_results):
    """Checks the summary doesn't state facts beyond what the agents actually reported."""
    case = CASES_BY_ID[case_id]
    response = eval_results[case_id]

    evidence_context = [
        str(response[key]) for key in
        ["sales_findings", "inventory_findings", "marketing_findings", "support_findings"]
        if response.get(key)
    ]
    evidence_context.append(str(response.get("contributing_factors", [])))
    if response.get("historical_context"):
        evidence_context.append(str(response["historical_context"]))

    test_case = LLMTestCase(
        input=case["question"], actual_output=response["root_cause_summary"],
        context=evidence_context or ["No additional evidence captured."],
    )
    assert_test(test_case, [HallucinationMetric(threshold=0.5)])