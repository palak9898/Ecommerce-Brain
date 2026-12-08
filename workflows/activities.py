from temporalio import activity
from tools.access_control import agent_context
from tools.identities import Agents
from tools import action_tools
from observability.langfuse_client import langfuse, observe
from observability.logging_config import logger

# temporal activity for work with side effect - modifying sql , calling api 
@activity.defn
@observe(name="execute_action_activity")
def execute_action_activity(action: dict) -> dict:
    """Synchronous activity: runs in thread pool so it never blocks the workflow event loop."""
    if langfuse is not None and hasattr(langfuse, "update_current_trace"):
        try:
            langfuse.update_current_trace(
                metadata={
                    "incident_id": action.get("incident_id"),
                    "action_type": action.get("action_type"),
                },
                tags=["hitl-execution"],
            )
        except Exception:
            pass

    action_type = action.get("action_type", "")
    params = action.get("params", {}) or {}
    incident_id = action.get("incident_id")

    try:
        with agent_context(Agents.ACTION_EXECUTOR):
            if action_type == "restock":
                sku = params.get("sku") or params.get("product_sku") or params.get("product") or params.get("name")
                qty = params.get("qty") or params.get("quantity") or params.get("units") or 100
                result = action_tools.restock(
                    sku=str(sku), qty=int(qty), product_name=params.get("product"), incident_id=incident_id
                )
            elif action_type == "pause_campaign":
                name = params.get("name") or params.get("campaign_name") or params.get("campaign") or "Festive Sale"
                result = action_tools.pause_campaign(name=str(name), incident_id=incident_id)
            elif action_type == "resume_campaign":
                name = params.get("name") or params.get("campaign_name") or params.get("campaign") or "Diwali Flash Deals"
                result = action_tools.resume_campaign(name=str(name), incident_id=incident_id)
            elif action_type == "create_discount":
                skus = params.get("skus") or params.get("products") or params.get("sku") or []
                pct = params.get("pct") or params.get("discount_pct") or params.get("discount") or 10.0
                result = action_tools.create_discount(
                    skus=skus, pct=float(pct),
                    duration_days=int(params.get("duration_days", 1)), incident_id=incident_id,
                )
            elif action_type == "create_ticket":
                subject = params.get("subject") or params.get("title") or "Ops Escalation: Incident issue"
                result = action_tools.create_ticket(
                    subject=str(subject), description=params.get("description", ""),
                    customer_id=params.get("customer_id"), incident_id=incident_id,
                )
            else:
                result = {"status": "unknown_action", "action_type": action_type}

            status = "success"
    except Exception as e:
        result = {"error": str(e)}
        status = "failed"
        logger.exception(
            "Action activity failed incident_id=%s action_type=%s",
            incident_id,
            action_type,
        )

    logger.info(
        "Action activity completed incident_id=%s action_type=%s status=%s",
        incident_id,
        action_type,
        status,
    )
    if langfuse is not None:
        try:
            if hasattr(langfuse, "update_current_span"):
                langfuse.update_current_span(output={"status": status, "result": result})
            if hasattr(langfuse, "flush"):
                langfuse.flush()
        except Exception:
            pass

    return {"action_type": action_type, "params": params, "status": status, "result": result}


@activity.defn
@observe(name="record_feedback_activity")
def record_feedback_activity(
    incident_id: str,
    synthesis: dict,
    executed_summaries: list[dict],
    total_proposed: int = None,
) -> dict:
    """Synchronous activity: runs embedding & DB operations in thread pool."""
    from memory.incident_memory import record_and_embed_new_incident
    from datetime import date

    try:
        actions_text = (
            "; ".join(f"{s.get('action_type')}({s.get('params')})" for s in executed_summaries)
            or "No actions executed"
        )
        outcome_description = (
            f"Actions executed: {actions_text}. Outcome pending next-day verification."
        )

        record_and_embed_new_incident(
            incident_id=incident_id,
            title=(synthesis.get("root_cause_summary") or "Live incident resolved via HITL approval")[:150],
            end_date=date.today(),
            root_cause_category=synthesis.get("root_cause_category", "unknown"),
            description=synthesis.get("root_cause_summary", ""),
            outcome_description=outcome_description,
            metric_recovered=None,
            recovery_days=None,
        )

        if langfuse is not None and total_proposed and hasattr(langfuse, "score_current_trace"):
            try:
                langfuse.score_current_trace(
                    name="hitl_approval_rate",
                    value=len(executed_summaries) / total_proposed,
                )
                if hasattr(langfuse, "flush"):
                    langfuse.flush()
            except Exception:
                pass

        logger.info("Incident feedback recorded incident_id=%s", incident_id)
        return {"incident_id": incident_id, "status": "feedback_recorded"}
    except Exception as e:
        logger.exception("Unable to record incident feedback incident_id=%s", incident_id)
        return {"incident_id": incident_id, "status": "feedback_error", "error": str(e)}