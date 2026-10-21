import asyncio, sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from datetime import date, timedelta
from graph.runner import run_turn
from workflows.client import start_approval_workflow, submit_decisions, get_workflow_result

YESTERDAY = (date.today() - timedelta(days=1)).isoformat()


async def main():
    thread_id = "hitl-demo-thread"

    print("--- Diagnose ---")
    diagnosis = run_turn(thread_id, "Why were sales low yesterday?", YESTERDAY)
    print(diagnosis["root_cause_summary"])

    print("\n--- Request fix ---")
    fix = run_turn(thread_id, "Fix the problem.", YESTERDAY)
    proposed = fix["proposed_actions"]
    for i, a in enumerate(proposed):
        print(f"[{i}] {a['action_type']}({a['params']}) — {a['rationale']}")

    workflow_id = await start_approval_workflow("INC-LIVE", proposed, {
        "root_cause_summary": fix["root_cause_summary"], "root_cause_category": fix["root_cause_category"],
    })
    print(f"\nWorkflow started: {workflow_id} — awaiting human approval...")

    # Simulate a human approving everything except the last proposed action
    decisions = {i: (i != len(proposed) - 1) for i in range(len(proposed))}
    print(f"Submitting decisions: {decisions}")
    await submit_decisions(workflow_id, decisions)

    result = await get_workflow_result(workflow_id)
    print("\n--- Execution result ---")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())