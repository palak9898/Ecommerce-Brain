from langchain_core.tools import StructuredTool
from pydantic import BaseModel

from llm_config import get_llm, LLMRole
from tools.identities import Agents
from memory.retrieval import retrieve_similar_incidents
from agents.base import run_tool_calling_loop
from agents.schemas import MemoryFindings
from observability.langfuse_client import langfuse, observe, get_callback_handler

class RetrieveArgs(BaseModel):
    query_text: str
    top_k: int = 3
    root_cause_category: str = None
    exclude_incident_id: str = None


MEMORY_TOOLS = [
    StructuredTool.from_function(
        retrieve_similar_incidents, name="retrieve_similar_incidents",
        description=("Retrieve past resolved incidents similar to a situation description. "
                      "Filter by root_cause_category (inventory/marketing/support) if a cause is suspected."),
        args_schema=RetrieveArgs,
    )
]

SYSTEM_PROMPT = """You are the Memory Agent in an e-commerce operations system.
Given a description of the current situation, retrieve similar past incidents using your tool,
then summarize what actions were taken historically and whether they worked.
Always state how similar the best match is and be explicit about outcomes and recovery time."""


def run(query_text: str, root_cause_hint: str = None) -> MemoryFindings:
    llm = get_llm(LLMRole.MEMORY_AGENT)
    handler = get_callback_handler()
    callbacks = [handler] if handler is not None else None
    user_message = f"Current situation: {query_text}"
    if root_cause_hint:
        user_message += f"\nSuspected root cause category: {root_cause_hint}"

    final_msg, trace = run_tool_calling_loop(llm, MEMORY_TOOLS, SYSTEM_PROMPT, user_message, Agents.MEMORY, callbacks=callbacks)

    matched = []
    for t in trace:
        if isinstance(t["result"], list):
            matched.extend(t["result"])

    structurer = llm.with_structured_output(MemoryFindings, method="function_calling")
    evidence = "\n".join(f"- {t['tool']}({t['args']}) -> {t['result']}" for t in trace)
    findings = structurer.invoke(
        f"Produce structured MemoryFindings from this evidence and analysis.\n\nEvidence:\n{evidence}\n\n"
        f"Analysis:\n{final_msg.content}"
    )
    if matched:
        findings.matched_incidents = [m["incident_id"] for m in matched]
        findings.most_similar_incident_id = matched[0]["incident_id"]
    return findings