from langchain_core.tools import StructuredTool
from pydantic import BaseModel

from llm_config import get_llm, LLMRole
from tools.identities import Agents
from tools import inventory_tools
from agents.base import run_tool_calling_loop
from agents.schemas import InventoryFindings
from observability.langfuse_client import get_callback_handler, langfuse, observe

class StockStatusArgs(BaseModel):
    target_date: str
    sku: str = None


class LowStockArgs(BaseModel):
    target_date: str
    low_stock_threshold: int = 20


class FunnelArgs(BaseModel):
    target_date: str
    sku: str = None


class LostSalesArgs(BaseModel):
    target_date: str
    baseline_conversion: float = 0.05


INVENTORY_TOOLS = [
    StructuredTool.from_function(inventory_tools.get_stock_status, name="get_stock_status",
        description="Stock quantity and status for products on a date.", args_schema=StockStatusArgs),
    StructuredTool.from_function(inventory_tools.get_low_or_out_of_stock, name="get_low_or_out_of_stock",
        description="Products out of stock or below a low-stock threshold on a date.", args_schema=LowStockArgs),
    StructuredTool.from_function(inventory_tools.get_funnel, name="get_funnel",
        description="Views/add-to-cart/purchases funnel for products on a date.", args_schema=FunnelArgs),
    StructuredTool.from_function(inventory_tools.estimate_lost_sales, name="estimate_lost_sales",
        description="Estimated lost revenue from out-of-stock products on a date.", args_schema=LostSalesArgs),
]

SYSTEM_PROMPT = """You are the Inventory Agent in an e-commerce operations system.
Investigate stock-outs, low-stock risk, and whether inventory impacted conversions/revenue, using ONLY your tools.
Always check the views/purchases funnel for out-of-stock products to see if demand existed but couldn't convert.
Stop calling tools once you have enough evidence."""


def run(question: str, target_date: str) -> InventoryFindings:
    llm = get_llm(LLMRole.DOMAIN_AGENT)
    handler = get_callback_handler()
    callbacks = [handler] if handler is not None else None
    user_message = f"Date in question: {target_date}\nUser question: {question}"
    final_msg, trace = run_tool_calling_loop(llm, INVENTORY_TOOLS, SYSTEM_PROMPT, user_message, Agents.INVENTORY, callbacks=callbacks)

    structurer = get_llm(LLMRole.DOMAIN_AGENT).with_structured_output(InventoryFindings, method="function_calling")
    evidence = "\n".join(f"- {t['tool']}({t['args']}) -> {t['result']}" for t in trace)
    findings = structurer.invoke(
        f"Produce structured InventoryFindings from this evidence and analysis.\n\nEvidence:\n{evidence}\n\n"
        f"Analysis:\n{final_msg.content}"
    )
    findings.evidence_used = [t["tool"] for t in trace]
    return findings