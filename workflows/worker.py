import asyncio
import os
from concurrent.futures import ThreadPoolExecutor
from temporalio.client import Client
from temporalio.worker import Worker

from workflows.approval_workflow import ActionApprovalWorkflow
from workflows.activities import execute_action_activity, record_feedback_activity
from observability.logging_config import logger

TEMPORAL_ADDRESS = os.getenv("TEMPORAL_ADDRESS", "localhost:7233")
TASK_QUEUE = os.getenv("TEMPORAL_TASK_QUEUE", "ops-brain-hitl")


async def main():
    client = await Client.connect(TEMPORAL_ADDRESS)
    
    # Supply thread pool executor for synchronous activities
    with ThreadPoolExecutor(max_workers=10) as activity_executor:
        worker = Worker(
            client,
            task_queue=TASK_QUEUE,
            workflows=[ActionApprovalWorkflow],
            activities=[execute_action_activity, record_feedback_activity],
            activity_executor=activity_executor,
        )
        logger.info("Temporal worker started task_queue=%s address=%s", TASK_QUEUE, TEMPORAL_ADDRESS)
        await worker.run()


if __name__ == "__main__":
    asyncio.run(main())