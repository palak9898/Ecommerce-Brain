import pytest
from concurrent.futures import ThreadPoolExecutor
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker

from workflows.approval_workflow import ActionApprovalWorkflow
from workflows.activities import execute_action_activity, record_feedback_activity


@pytest.mark.asyncio
@pytest.mark.integration
async def test_approval_workflow_executes_approved_and_skips_rejected():
    async with await WorkflowEnvironment.start_local() as env:
        with ThreadPoolExecutor(max_workers=10) as activity_executor:
            async with Worker(
                env.client,
                task_queue="test-queue",
                workflows=[ActionApprovalWorkflow],
                activities=[execute_action_activity, record_feedback_activity],
                activity_executor=activity_executor,
            ):
                handle = await env.client.start_workflow(
                    ActionApprovalWorkflow.run,
                    args=[
                        "INC-LIVE",
                        [
                            {"action_type": "restock", "params": {"sku": "ELEC-002", "qty": 100}, "rationale": "r1"},
                            {"action_type": "create_ticket", "params": {"subject": "test"}, "rationale": "r2"},
                        ],
                        {"root_cause_summary": "test", "root_cause_category": "inventory"},
                    ],
                    id="test-approval-wf",
                    task_queue="test-queue",
                )
                await handle.signal("submit_decisions", {0: True, 1: False})
                result = await handle.result()

                assert len(result["executed"]) == 1 and result["executed"][0]["action_type"] == "restock"
                assert len(result["skipped"]) == 1
                assert result["feedback"]["status"] == "feedback_recorded"