from typing import TypedDict, Optional


class OpsState(TypedDict, total=False):
    thread_id: str
    user_question: str
    target_date: str
    intent: str
    agents_to_run: list[str]
    sales_findings: Optional[dict]
    inventory_findings: Optional[dict]
    marketing_findings: Optional[dict]
    support_findings: Optional[dict]
    memory_findings: Optional[dict]
    synthesis: Optional[dict]
    proposed_actions: Optional[list[dict]]
    reflection_notes: Optional[dict]
    retry_count: int
    final_response: Optional[dict]