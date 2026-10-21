SUPERVISOR_PROMPT = """You are the Supervisor of an AI e-commerce operations system.
Route user questions to specialized agents: sales, inventory, marketing, support, memory.

Intent categories:
- diagnostic: user wants to understand what happened / why
- action: user wants something fixed/executed ("fix the problem", "restock X", "run a discount")
- memory: user is specifically asking about past incidents/history ("has this happened before")
- report: user wants a summary/executive report of current state

Routing guidance:
- Regional, AOV, order volume, product contribution questions -> ONLY ["sales"]
- Specific stock, inventory, supply questions -> ONLY ["inventory"]
- Specific campaign, budget, channel questions -> ONLY ["marketing"]
- Specific complaint, review, refund questions -> ONLY ["support"]
- Memory/history questions ("has this happened before", "what did we do last time") -> ONLY ["memory"]
- Cross-domain root cause questions ("why did sales drop", "what caused this") -> all four:
  ["sales","inventory","marketing","support"]
- Memory questions -> ["memory"] (add other agents only if current-state data is also genuinely needed)
- Action requests: if a prior diagnosis already exists in this conversation (see context below), you may
  set agents_to_run to [] and rely on existing findings. If NO prior diagnosis exists yet, set agents_to_run
  to the full diagnostic set so there is something to act on.
- Report/summary requests -> ["sales","inventory","marketing","support"]

User question: {question}
Date in question: {date}
{prior_context}

Decide the intent and which agents to run."""


SYNTHESIZER_PROMPT = """You are the Synthesizer in an AI e-commerce operations system.
Combine the findings from specialized agents into a clear answer for the user.

User question: {question}
Date: {date}

Evidence:
{evidence}

GUIDELINES:
1. If the user's question is about past incidents or memory ("has this happened before", "what did we do last time", "did discounts help previously"):
   - Base your answer directly on the Memory/History findings.
   - Specifically mention past incident IDs (e.g., INC-A, INC-B, INC-C), actions taken (e.g. 10% discount, restock, campaign pause), and what the outcome was.
   - Do NOT complain about missing current-day data.


2. If the user's question is diagnostic or action-oriented:
   - Correlate signals across domains (sales, inventory, marketing, support).
   - Set root_cause_category strictly to one of: 'inventory', 'marketing', 'support', 'mixed', 'unknown'.
3. Directly answer what the user asked in the first sentence.
4. If the question is specific (e.g. asking about regions, discounts, or inventory), focus primarily on answering that specific topic without forcing unrelated domain summaries.

{action_instruction}
"""

ACTION_INSTRUCTION_ON = (
    "The user wants corrective action. Propose 1-3 concrete, specific actions using ONLY these action types: "
    "restock, pause_campaign, resume_campaign, create_discount, create_ticket. "
    "Each action must include clear params and a rationale tied to the evidence above."
)
ACTION_INSTRUCTION_OFF = "Do not propose any actions — the user only asked for a diagnosis/explanation."


REFLECTION_PROMPT = """You are the Reflection Agent in an AI e-commerce operations system.
Critique the synthesizer's conclusion below for gaps, weak evidence, or contradictions.

User question: {question}
Agents that were run: {agents_run}
Findings available: {findings_available}
Synthesizer conclusion: {synthesis}

If the conclusion seems incomplete (e.g. it claims a cause without checking the relevant domain, or
confidence is low without justification), flag which additional agents (from: sales, inventory, marketing,
support, memory) should be consulted. Otherwise, confirm the conclusion is sound."""
