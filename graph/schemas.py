# In graph/schemas.py
from typing import Literal, Optional
from pydantic import BaseModel, Field

RootCauseCategory = Literal["inventory", "marketing", "support", "mixed", "unknown", "none"]


class RoutingDecision(BaseModel):
    
    intent: Literal[
        "diagnostic",
        "action",
        "memory",
        "report",
        "general_inquiry",
        "out_of_scope",
    ] = Field(
        ...,
        description=(
            "diagnostic: business investigation; "
            "action: request to fix/execute; "
            "memory: recall past incidents; "
            "report: summary/health report; "
            "general_inquiry: questions about the AI itself, capabilities, or greetings; "
            "out_of_scope: non-ecommerce, destructive, or unauthorized requests."
        ),
    )
    agents_to_run: list[str] = Field(
        default_factory=list,
        description="subset of: sales, inventory, marketing, support, memory. MUST be empty for general_inquiry and out_of_scope.",
    )
    direct_response: Optional[str] = Field(
        None,
        description="Immediate response to the user for general_inquiry or out_of_scope requests.",
    )
    reasoning: str


class SynthesisResult(BaseModel):
    root_cause_summary: str = Field(..., description="Clear explanation of what happened")
    root_cause_category: RootCauseCategory = Field(
        ...,
        description="Must be strictly one of: 'inventory', 'marketing', 'support', 'mixed', 'unknown', or 'none'",
    )
    contributing_factors: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0, le=1)


class ProposedAction(BaseModel):
    action_type: str
    params: dict
    rationale: str
    priority: int = 1


class SynthesizerOutput(BaseModel):
    synthesis: SynthesisResult
    proposed_actions: list[ProposedAction] = Field(default_factory=list)


class ReflectionResult(BaseModel):
    has_gaps: bool
    missing_agents: list[str] = Field(default_factory=list)
    critique: str
    revised_confidence: Optional[float] = None


class FinalResponse(BaseModel):
    question: str
    date: str
    intent: str
    root_cause_summary: str
    root_cause_category: str
    contributing_factors: list[str] = Field(default_factory=list)
    confidence: float
    proposed_actions: list[dict] = Field(default_factory=list)
    requires_approval: bool
    historical_context: Optional[dict] = None
    reflection_notes: Optional[dict] = None
    agents_invoked: list[str] = Field(default_factory=list)
    sales_findings: Optional[dict] = None
    inventory_findings: Optional[dict] = None
    marketing_findings: Optional[dict] = None
    support_findings: Optional[dict] = None