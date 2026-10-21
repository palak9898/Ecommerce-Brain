import asyncio
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from datetime import date, timedelta
from graph.runner import run_turn
from workflows.client import start_approval_workflow, submit_decisions, get_workflow_result
from observability.langfuse_client import flush

YESTERDAY = (date.today() - timedelta(days=1)).isoformat()
CHECKLIST = []


def check(label, condition):
    CHECKLIST.append((label, bool(condition)))
    print(f"  [{'OK' if condition else 'FAIL'}] {label}")


async def main():
    thread_id = "final-smoke-test"

    print("\n1) DIAGNOSTIC — cross-domain root cause reasoning")
    diag = run_turn(thread_id, "Why did sales drop yesterday?", YESTERDAY)
    check("Multiple agents orchestrated in parallel", len(diag["agents_invoked"]) >= 2)
    check("Structured output returned", "root_cause_category" in diag)
    check("Root cause correctly identifies inventory/mixed", diag["root_cause_category"] in ("inventory", "mixed"))
    check("Reflection step ran", diag.get("reflection_notes") is not None)

    print("\n2) MEMORY — recall past incidents")
    mem = run_turn(thread_id, "What did we do last time sales dropped like this?", YESTERDAY)
    check("Long-term memory retrieval occurred", mem.get("historical_context") is not None)
    check("Correct historical incident matched",
          (mem.get("historical_context") or {}).get("most_similar_incident_id") == "INC-A")

    print("\n3) ACTION REQUEST — reuses short-term memory, proposes actions")
    fix = run_turn(thread_id, "Fix the problem.", YESTERDAY)
    check("Intent correctly classified as action", fix["intent"] == "action")
    check("Actions proposed, pending approval", fix["requires_approval"] and len(fix["proposed_actions"]) > 0)

    print("\n4) HUMAN-IN-THE-LOOP — partial approval, gated execution")
    workflow_id = await start_approval_workflow("INC-LIVE", fix["proposed_actions"], {
        "root_cause_summary": fix["root_cause_summary"], "root_cause_category": fix["root_cause_category"],
    })
    decisions = {i: (i == 0) for i in range(len(fix["proposed_actions"]))}  # approve only the first action
    await submit_decisions(workflow_id, decisions)
    result = await get_workflow_result(workflow_id)
    check("Only approved actions executed", len(result["executed"]) == sum(decisions.values()))
    check("Rejected actions skipped", len(result["skipped"]) == len(decisions) - sum(decisions.values()))
    check("Feedback loop wrote back to memory", result["feedback"]["status"] == "feedback_recorded")

    print("\n5) REPORTING — executive summary intent")
    report = run_turn("final-smoke-report", "Summarize yesterday's business health.", YESTERDAY)
    check("Report intent classified correctly", report["intent"] == "report")
    check("Report covers multiple domains", len(report["agents_invoked"]) >= 3)

    flush()

    print("\n=== CHECKLIST SUMMARY ===")
    passed = sum(1 for _, ok in CHECKLIST if ok)
    for label, ok in CHECKLIST:
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}")
    print(f"\n{passed}/{len(CHECKLIST)} capability checks passed.")


if __name__ == "__main__":
    asyncio.run(main())