from datetime import timedelta  # used for time durations 
from temporalio import workflow # gives workflow functonality 
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from workflows.activities import execute_action_activity, record_feedback_activity


@workflow.defn
class ActionApprovalWorkflow:
    def __init__(self) -> None:
        self._decisions: dict = None # initially human has not made any decisions yet 

    @workflow.signal   # signal how external application sends information into running workflow # it changes state 
    def submit_decisions(self, decisions: dict) -> None:
        self._decisions = decisions

    @workflow.query # it do not changes state 
    def status(self) -> str:
        return "awaiting_approval" if self._decisions is None else "approved_received"

    @workflow.run
    async def run(self, incident_id: str, proposed_actions: list[dict], synthesis: dict) -> dict:
        # Wait until human decision signal arrives
        await workflow.wait_condition(lambda: self._decisions is not None) ## pause here until _decision is no longer None 

        # Retry at most twice with a 15-second timeout so it never hangs indefinitely
        activity_retry_policy = RetryPolicy(
            maximum_attempts=2,
            initial_interval=timedelta(seconds=1),
        )

        executed, skipped = [], []
        for idx, action in enumerate(proposed_actions):
            # Support both integer keys (0) and string keys ("0")
            approved = (
                self._decisions.get(idx, False)
                if idx in self._decisions
                else self._decisions.get(str(idx), False)  # if no decision exists put default false
            )

            action_with_incident = {**action, "incident_id": incident_id}
            if approved:
                result = await workflow.execute_activity(
                    execute_action_activity,
                    action_with_incident,
                    start_to_close_timeout=timedelta(seconds=15),
                    retry_policy=activity_retry_policy,
                )
                executed.append(result)
            else:
                skipped.append(action)

        feedback = None
        if executed:
            feedback = await workflow.execute_activity(
                record_feedback_activity,
                args=[incident_id, synthesis, executed, len(proposed_actions)],
                start_to_close_timeout=timedelta(seconds=15),
                retry_policy=activity_retry_policy,
            )

        return {
            "incident_id": incident_id,
            "executed": executed,
            "skipped": skipped,
            "feedback": feedback,
        }