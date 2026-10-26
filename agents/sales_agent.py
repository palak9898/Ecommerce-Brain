from langchain_core.tools import StructuredTool
from pydantic import BaseModel

from llm_config import get_llm, LLMRole
from tools.identities import Agents
from tools import sales_tools
from agents.base import run_tool_calling_loop
from agents.schemas import SalesFindings
from observability.langfuse_client import get_callback_handler, langfuse, observe
from agents.schemas import SalesFindings

class DateRangeArgs(BaseModel):
    start_date: str
    end_date: str

class RecentActionsArgs(BaseModel):
    limit: int = 5

class ComparePeriodsArgs(BaseModel):
    period_a_start: str
    period_a_end: str
    period_b_start: str
    period_b_end: str


class TopProductsArgs(BaseModel):
    target_date: str
    limit: int = 5


class SingleDateArgs(BaseModel):
    target_date: str


class AnomalyArgs(BaseModel):
    target_date: str
    lookback_days: int = 14


SALES_TOOLS = [
    StructuredTool.from_function(
        sales_tools.get_daily_metrics,
        name="get_daily_metrics",
        description="Get order count, revenue, and AOV per day in a date range.",
        args_schema=DateRangeArgs,
    ),
    StructuredTool.from_function(
        sales_tools.compare_periods,
        name="compare_periods",
        description="Compare aggregate revenue/order metrics between two date ranges.",
        args_schema=ComparePeriodsArgs,
    ),
    StructuredTool.from_function(
        sales_tools.get_top_products,
        name="get_top_products",
        description="Top products by revenue for a given date.",
        args_schema=TopProductsArgs,
    ),
    StructuredTool.from_function(
        sales_tools.get_region_breakdown,
        name="get_region_breakdown",
        description="Revenue/order breakdown by region for a given date.",
        args_schema=SingleDateArgs,
    ),
    StructuredTool.from_function(
        sales_tools.detect_anomaly,
        name="detect_anomaly",
        description="Check whether a date's revenue is statistically anomalous vs trailing baseline.",
        args_schema=AnomalyArgs,
    ),
    StructuredTool.from_function(
        sales_tools.get_recent_executed_actions,
        name="get_recent_executed_actions",
        description="Retrieve recently approved operational actions (restocks, campaign changes, discounts, tickets) executed by operations.",
        args_schema=RecentActionsArgs,
    ),
]

SYSTEM_PROMPT = """You are the Sales Agent in an e-commerce operations system.
Investigate revenue, order volume, AOV, regional, and anomaly questions using ONLY your tools.
When asked about what actions were recently taken or executed by operations, use get_recent_executed_actions.
Stop calling tools once you have enough evidence."""


@observe(name="sales_agent")
def run(question: str, target_date: str) -> SalesFindings:
    llm = get_llm(LLMRole.DOMAIN_AGENT)
    handler = get_callback_handler()
    callbacks = [handler] if handler is not None else None

    user_message = f"Date in question: {target_date}\nUser question: {question}"

    final_msg, trace = run_tool_calling_loop(
        llm,
        SALES_TOOLS,
        SYSTEM_PROMPT,
        user_message,
        Agents.SALES,
        callbacks=callbacks,
    )

    structurer = get_llm(LLMRole.DOMAIN_AGENT).with_structured_output(SalesFindings, method="function_calling")
    evidence = "\n".join(f"- {t['tool']}({t['args']}) -> {t['result']}" for t in trace)

    invoke_config = {"callbacks": callbacks} if callbacks else {}
    findings = structurer.invoke(
        f"Produce structured SalesFindings from this evidence and analysis.\n\nEvidence:\n{evidence}\n\n"
        f"Analysis:\n{final_msg.content}",
        config=invoke_config if invoke_config else None,
    )
    findings.evidence_used = [t["tool"] for t in trace]

    if langfuse is not None and hasattr(langfuse, "update_current_span"):
        try:
            langfuse.update_current_span(
                input={"question": question, "target_date": target_date},
                output=findings.model_dump(),
            )
        except Exception:
            pass

    return findings