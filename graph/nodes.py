from agents import sales_agent, inventory_agent, marketing_agent, support_agent, memory_agent
from llm_config import get_llm, LLMRole
from graph.state import OpsState
from graph.schemas import RoutingDecision, SynthesizerOutput, ReflectionResult, FinalResponse
from graph.prompts import (
    SUPERVISOR_PROMPT,
    SYNTHESIZER_PROMPT,
    ACTION_INSTRUCTION_ON,
    ACTION_INSTRUCTION_OFF,
    REFLECTION_PROMPT,
)
from observability.langfuse_client import get_callback_handler, langfuse, observe


@observe(name="supervisor_node")
def supervisor_node(state: OpsState) -> dict:
    llm = get_llm(LLMRole.SUPERVISOR).with_structured_output(
        RoutingDecision, method="function_calling"
    )
    handler = get_callback_handler()
    callbacks = [handler] if handler is not None else None

    prior_context = ""
    if state.get("synthesis"):
        prior_context = f"Prior diagnosis in this conversation: {state['synthesis']}"

    prompt = SUPERVISOR_PROMPT.format(
        question=state["user_question"],
        date=state["target_date"],
        prior_context=prior_context,
    )

    invoke_config = {"callbacks": callbacks} if callbacks else {}
    decision = llm.invoke(prompt, config=invoke_config if invoke_config else None)

    if langfuse is not None and hasattr(langfuse, "update_current_span"):
        try:
            langfuse.update_current_span(output=decision.model_dump())
        except Exception:
            pass

    return {
        "intent": decision.intent,
        "agents_to_run": decision.agents_to_run,
        "direct_response": decision.direct_response,
    }


def route_to_agents(state: OpsState):
    # Guardrail bypass: skip all domain agents for greetings, general inquiries, and out-of-scope requests
    if state.get("intent") in ("general_inquiry", "out_of_scope"):
        return ["final_response_node"]

    mapping = {
        "sales": "sales_node",
        "inventory": "inventory_node",
        "marketing": "marketing_node",
        "support": "support_node",
        "memory": "memory_node",
    }
    agents = state.get("agents_to_run") or []
    targets = [mapping[a] for a in agents if a in mapping]
    return targets or ["synthesizer_node"]


@observe(name="sales_node")
def sales_node(state: OpsState) -> dict:
    findings = sales_agent.run(state["user_question"], state["target_date"])
    return {"sales_findings": findings.model_dump()}


@observe(name="inventory_node")
def inventory_node(state: OpsState) -> dict:
    findings = inventory_agent.run(state["user_question"], state["target_date"])
    return {"inventory_findings": findings.model_dump()}


@observe(name="marketing_node")
def marketing_node(state: OpsState) -> dict:
    findings = marketing_agent.run(state["user_question"], state["target_date"])
    return {"marketing_findings": findings.model_dump()}


@observe(name="support_node")
def support_node(state: OpsState) -> dict:
    findings = support_agent.run(state["user_question"], state["target_date"])
    return {"support_findings": findings.model_dump()}


@observe(name="memory_node")
def memory_node(state: OpsState) -> dict:
    root_cause_hint = (state.get("synthesis") or {}).get("root_cause_category")
    findings = memory_agent.run(state["user_question"], root_cause_hint=root_cause_hint)
    return {"memory_findings": findings.model_dump()}


@observe(name="synthesizer_node")
def synthesizer_node(state: OpsState) -> dict:
    llm = get_llm(LLMRole.SYNTHESIZER).with_structured_output(
        SynthesizerOutput, method="function_calling"
    )
    handler = get_callback_handler()
    callbacks = [handler] if handler is not None else None

    evidence_parts = []
    for key, label in [
        ("sales_findings", "Sales"),
        ("inventory_findings", "Inventory"),
        ("marketing_findings", "Marketing"),
        ("support_findings", "Support"),
        ("memory_findings", "Memory/History"),
    ]:
        if state.get(key):
            evidence_parts.append(f"{label} findings:\n{state[key]}")
    evidence_text = "\n\n".join(evidence_parts) or "No domain findings available."

    want_actions = state.get("intent") == "action"
    prompt = SYNTHESIZER_PROMPT.format(
        question=state["user_question"],
        date=state["target_date"],
        evidence=evidence_text,
        action_instruction=ACTION_INSTRUCTION_ON if want_actions else ACTION_INSTRUCTION_OFF,
    )

    invoke_config = {"callbacks": callbacks} if callbacks else {}
    result = llm.invoke(prompt, config=invoke_config if invoke_config else None)

    if langfuse is not None and hasattr(langfuse, "update_current_span"):
        try:
            langfuse.update_current_span(output=result.model_dump())
        except Exception:
            pass

    return {
        "synthesis": result.synthesis.model_dump(),
        "proposed_actions": [a.model_dump() for a in result.proposed_actions],
    }


@observe(name="reflection_node")
def reflection_node(state: OpsState) -> dict:
    llm = get_llm(LLMRole.REFLECTION).with_structured_output(
        ReflectionResult, method="function_calling"
    )
    handler = get_callback_handler()
    callbacks = [handler] if handler is not None else None

    findings_available = [
        k
        for k in [
            "sales_findings",
            "inventory_findings",
            "marketing_findings",
            "support_findings",
            "memory_findings",
        ]
        if state.get(k)
    ]
    prompt = REFLECTION_PROMPT.format(
        question=state["user_question"],
        agents_run=state.get("agents_to_run"),
        findings_available=findings_available,
        synthesis=state.get("synthesis"),
    )

    invoke_config = {"callbacks": callbacks} if callbacks else {}
    result = llm.invoke(prompt, config=invoke_config if invoke_config else None)

    if langfuse is not None:
        try:
            if hasattr(langfuse, "update_current_span"):
                langfuse.update_current_span(output=result.model_dump())
            if hasattr(langfuse, "score_current_span"):
                langfuse.score_current_span(name="has_gaps", value=1 if result.has_gaps else 0)
        except Exception:
            pass

    return {"reflection_notes": result.model_dump()}


def route_after_reflection(state: OpsState):
    notes = state.get("reflection_notes") or {}
    if notes.get("has_gaps") and notes.get("missing_agents") and state.get("retry_count", 0) == 0:
        return "retry_agents"
    return "final_response_node"


def retry_dispatch_node(state: OpsState) -> dict:
    missing = (state.get("reflection_notes") or {}).get("missing_agents", [])
    return {"agents_to_run": missing, "retry_count": state.get("retry_count", 0) + 1}


@observe(name="final_response_node")
def final_response_node(state: OpsState) -> dict:
    intent = state.get("intent", "diagnostic")

    # Handle greetings / general inquiries / out of scope directly
    if intent in ("general_inquiry", "out_of_scope") or state.get("direct_response"):
        response_text = state.get("direct_response") or (
            "Hello! I am your AI E-commerce Operations Manager. "
            "I can help you diagnose sales drops, monitor stock levels, analyze marketing campaigns, "
            "track customer support issues, recall past incident playbooks, or execute corrective actions with human approval. "
            "How can I assist you today?"
        )
        final = FinalResponse(
            question=state["user_question"],
            date=state["target_date"],
            intent=intent,
            root_cause_summary=response_text,
            root_cause_category="none",
            contributing_factors=[],
            confidence=1.0,
            proposed_actions=[],
            requires_approval=False,
            historical_context=None,
            reflection_notes=None,
            agents_invoked=[],
        )
        return {"final_response": final.model_dump()}

    synthesis = state.get("synthesis") or {}
    findings_map = {
        "sales": "sales_findings",
        "inventory": "inventory_findings",
        "marketing": "marketing_findings",
        "support": "support_findings",
        "memory": "memory_findings",
    }
    agents_invoked = [name for name, key in findings_map.items() if state.get(key)]

    final = FinalResponse(
        question=state["user_question"],
        date=state["target_date"],
        intent=intent,
        root_cause_summary=synthesis.get("root_cause_summary", ""),
        root_cause_category=synthesis.get("root_cause_category", "unknown"),
        contributing_factors=synthesis.get("contributing_factors", []),
        confidence=synthesis.get("confidence", 0.0),
        proposed_actions=state.get("proposed_actions") or [],
        requires_approval=bool(state.get("proposed_actions")),
        historical_context=state.get("memory_findings"),
        reflection_notes=state.get("reflection_notes"),
        agents_invoked=agents_invoked,
        sales_findings=state.get("sales_findings"),
        inventory_findings=state.get("inventory_findings"),
        marketing_findings=state.get("marketing_findings"),
        support_findings=state.get("support_findings"),
    )

    if langfuse is not None and hasattr(langfuse, "score_current_trace"):
        try:
            langfuse.score_current_trace(
                name="reflection_triggered",
                value=1 if (state.get("reflection_notes") or {}).get("has_gaps") else 0,
            )
            langfuse.score_current_trace(name="synthesis_confidence", value=final.confidence)
        except Exception:
            pass

    return {"final_response": final.model_dump()}
