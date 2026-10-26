from langchain_core.tools import StructuredTool
from pydantic import BaseModel

from llm_config import get_llm, LLMRole
from tools.identities import Agents
from tools import marketing_tools
from agents.base import run_tool_calling_loop
from agents.schemas import MarketingFindings
from observability.langfuse_client import langfuse, observe, get_callback_handler

class NoArgs(BaseModel):
    pass

class ActivePromotionsArgs(BaseModel):
    target_date: str = None

class CampaignMetricsArgs(BaseModel):
    campaign_name: str
    start_date: str
    end_date: str


class UnderperformArgs(BaseModel):
    target_date: str
    drop_threshold_pct: float = 30.0


class SingleDateArgs(BaseModel):
    target_date: str


MARKETING_TOOLS = [
    StructuredTool.from_function(marketing_tools.get_campaign_status, name="get_campaign_status",  # marketing_tools.get_campaign_tools converts python functions to langchain tools 
        description="Status, channel, and budget for all campaigns.", args_schema=NoArgs),
    StructuredTool.from_function(marketing_tools.get_campaign_metrics, name="get_campaign_metrics",
        description="Daily impressions/clicks/spend/conversions for a named campaign over a date range.",
        args_schema=CampaignMetricsArgs),  # campaign_name, start_date and end_date is passed as argument to get_campaign_metrics
    StructuredTool.from_function(marketing_tools.get_paused_or_underperforming, name="get_paused_or_underperforming",
        description="Campaigns that are paused or dropped sharply vs trailing baseline.", args_schema=UnderperformArgs),
    StructuredTool.from_function(marketing_tools.get_channel_performance, name="get_channel_performance",
        description="Spend/conversions/clicks aggregated by channel for a date.", args_schema=SingleDateArgs),
    StructuredTool.from_function(marketing_tools.get_products_with_active_campaigns,
        name="get_products_with_active_campaigns",
        description="SKUs currently targeted by an active campaign (for cross-domain correlation).", args_schema=NoArgs),
        # --- NEW PROMOTIONS TOOL ---
    StructuredTool.from_function(
        marketing_tools.get_active_promotions,
        name="get_active_promotions",
        description="Retrieve all currently active promotions, discounts, and discounted SKUs.",
        args_schema=ActivePromotionsArgs,
    ),
]

SYSTEM_PROMPT = """You are the Marketing Agent in an e-commerce operations system.
Investigate campaign performance, active discounts/promotions, paused/missed promotions, and channel issues using ONLY your tools.
When asked about discounts or promotions, ALWAYS check active promotions using get_active_promotions.
Stop calling tools once you have enough evidence."""


def run(question: str, target_date: str) -> MarketingFindings:
    llm = get_llm(LLMRole.DOMAIN_AGENT)
    handler = get_callback_handler()
    callbacks = [handler] if handler is not None else None
    user_message = f"Date in question: {target_date}\nUser question: {question}"
    final_msg, trace = run_tool_calling_loop(llm, MARKETING_TOOLS, SYSTEM_PROMPT, user_message, Agents.MARKETING, callbacks=callbacks)

    structurer = get_llm(LLMRole.DOMAIN_AGENT).with_structured_output(MarketingFindings, method="function_calling")
    evidence = "\n".join(f"- {t['tool']}({t['args']}) -> {t['result']}" for t in trace)
    findings = structurer.invoke(
        f"Produce structured MarketingFindings from this evidence and analysis.\n\nEvidence:\n{evidence}\n\n"
        f"Analysis:\n{final_msg.content}"
    )
    findings.evidence_used = [t["tool"] for t in trace]
    return findings