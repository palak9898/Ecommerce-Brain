import pytest
from graph.runner import run_turn
from eval.dataset import EVAL_CASES


@pytest.fixture(scope="session")
def eval_results():
    results = {}
    for case in EVAL_CASES:
        thread_id = f"eval-{case['id']}"
        if case.get("requires_prior_turn"):
            run_turn(thread_id, "Why were sales low yesterday?", case["target_date"])
        results[case["id"]] = run_turn(thread_id, case["question"], case["target_date"])
    return results