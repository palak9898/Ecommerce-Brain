from langchain_core.tools import StructuredTool
from pydantic import BaseModel
from langfuse import observe
from langfuse.langchain import CallbackHandler

from llm_config import get_llm, LLMRole
from tools.identities import Agents
from tools import support_tools
from agents.base import run_tool_calling_loop
from agents.schemas import SupportFindings
from observability.langfuse_client import langfuse

class SupportTicketsArgs(BaseModel):
    status: str = "open"

class ComplaintsArgs(BaseModel):
    target_date: str
    category: str = None


class TrendArgs(BaseModel):
    start_date: str
    end_date: str


class SingleDateArgs(BaseModel):
    target_date: str


SUPPORT_TOOLS = [
    StructuredTool.from_function(support_tools.get_complaints, name="get_complaints",
        description="Complaint records for a date, optionally filtered by category.", args_schema=ComplaintsArgs),
    StructuredTool.from_function(support_tools.get_complaint_trend, name="get_complaint_trend",
        description="Daily complaint counts by category over a date range.", args_schema=TrendArgs),
    StructuredTool.from_function(support_tools.get_refund_rate, name="get_refund_rate",
        description="Refund count and refund rate for a date.", args_schema=SingleDateArgs),
    StructuredTool.from_function(support_tools.get_dominant_complaint_category, name="get_dominant_complaint_category",
        description="Most frequent complaint category for a date.", args_schema=SingleDateArgs),
    StructuredTool.from_function(support_tools.get_support_tickets,name="get_support_tickets",
        description="Retrieve escalated support and operations tickets by status (e.g., 'open', 'closed').",args_schema=SupportTicketsArgs,
    ),
]

# 3. Update the System Prompt so the agent knows when to use it
SYSTEM_PROMPT = """You are the Support Agent in an e-commerce operations system.
Investigate customer complaints, refund/return rates, customer friction points, and support tickets using ONLY your tools.
When asked about open tickets, escalations, or past reported issues, use get_support_tickets.
Stop calling tools once you have enough evidence."""


@observe(name="support_agent")
def run(question: str, target_date: str) -> SupportFindings:
    llm = get_llm(LLMRole.DOMAIN_AGENT)
    handler = CallbackHandler()
    user_message = f"Date in question: {target_date}\nUser question: {question}"

    final_msg, trace = run_tool_calling_loop(
        llm, SUPPORT_TOOLS, SYSTEM_PROMPT, user_message, Agents.SUPPORT, callbacks=[handler]
    )

    structurer = get_llm(LLMRole.DOMAIN_AGENT).with_structured_output(SupportFindings, method="function_calling")
    evidence = "\n".join(f"- {t['tool']}({t['args']}) -> {t['result']}" for t in trace)
    findings = structurer.invoke(
        f"Produce structured SupportFindings from this evidence and analysis.\n\nEvidence:\n{evidence}\n\n"
        f"Analysis:\n{final_msg.content}",
        config={"callbacks": [handler]},
    )
    findings.evidence_used = [t["tool"] for t in trace]

    langfuse.update_current_span(
        input={"question": question, "target_date": target_date},
        output=findings.model_dump(),
    )
    return findings