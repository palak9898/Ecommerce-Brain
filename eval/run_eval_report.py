import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from graph.runner import run_turn
from eval.dataset import EVAL_CASES


def main():
    passed = failed = 0
    for case in EVAL_CASES:
        thread_id = f"eval-report-{case['id']}"
        if case.get("requires_prior_turn"):
            run_turn(thread_id, "Why were sales low yesterday?", case["target_date"])
        response = run_turn(thread_id, case["question"], case["target_date"])

        ok = response["intent"] == case["expected_intent"]
        expected_subset = set(case.get("expected_agents_subset") or [])
        if expected_subset:
            ok = ok and expected_subset.issubset(set(response.get("agents_invoked", [])))

        status = "PASS" if ok else "FAIL"
        passed += ok
        failed += not ok
        print(f"[{status}] {case['id']:15} intent={response['intent']:10} agents={response.get('agents_invoked')}")

    print(f"\n{passed} passed, {failed} failed out of {len(EVAL_CASES)}")


if __name__ == "__main__":
    main()