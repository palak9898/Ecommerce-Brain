from typing import Literal, Optional
from pydantic import BaseModel, Field

RootCauseCategory = Literal["inventory", "marketing", "support", "mixed", "unknown"]


class RoutingDecision(BaseModel):
    intent: Literal["diagnostic", "action", "memory", "report"] = Field(
        ..., description="one of: diagnostic, action, memory, report"
    )
    agents_to_run: list[str] = Field(
        default_factory=list,
        description="subset of: sales, inventory, marketing, support, memory",
    )
    reasoning: str


class SynthesisResult(BaseModel):
    root_cause_summary: str = Field(..., description="Clear explanation of what happened")
    root_cause_category: RootCauseCategory = Field(
        ...,
        description="Must be strictly one of: 'inventory', 'marketing', 'support', 'mixed', or 'unknown'",
    )
    contributing_factors: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0, le=1)


class ProposedAction(BaseModel):
    action_type: str  # restock | pause_campaign | resume_campaign | create_discount | create_ticket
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