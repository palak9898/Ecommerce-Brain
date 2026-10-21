import os
import uuid
from temporalio.client import Client

TEMPORAL_ADDRESS = os.getenv("TEMPORAL_ADDRESS", "localhost:7233")
TASK_QUEUE = os.getenv("TEMPORAL_TASK_QUEUE", "ops-brain-hitl")

_client = None


async def get_client():
    global _client
    if _client is None:
        _client = await Client.connect(TEMPORAL_ADDRESS) # wait for network operation to finish without blocking the async event loop 
    return _client


async def start_approval_workflow(incident_id: str, proposed_actions: list[dict], synthesis: dict) -> str:
    from workflows.approval_workflow import ActionApprovalWorkflow

    client = await get_client()
    workflow_id = f"action-approval-{incident_id}-{uuid.uuid4().hex[:8]}"
    await client.start_workflow(     # send request to temporal and wait for confirmation 
        ActionApprovalWorkflow.run,
        args=[incident_id, proposed_actions, synthesis], # synthesis represent overall analysis produced by your agent 
        id=workflow_id, task_queue=TASK_QUEUE,
    )
    return workflow_id


async def submit_decisions(workflow_id: str, decisions: dict[int, bool]):
    client = await get_client()
    handle = client.get_workflow_handle(workflow_id)
    await handle.signal("submit_decisions", decisions)


async def get_workflow_result(workflow_id: str) -> dict:
    client = await get_client()
    handle = client.get_workflow_handle(workflow_id)
    return await handle.result()


async def get_workflow_status(workflow_id: str) -> str:
    client = await get_client()
    handle = client.get_workflow_handle(workflow_id)
    return await handle.query("status")