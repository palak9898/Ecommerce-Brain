from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from graph.state import OpsState
from graph.nodes import (
    supervisor_node, sales_node, inventory_node, marketing_node, support_node, memory_node,
    synthesizer_node, reflection_node, retry_dispatch_node, final_response_node,
    route_to_agents, route_after_reflection,
)

AGENT_PATH_MAP = {
    "sales_node": "sales_node",
    "inventory_node": "inventory_node",
    "marketing_node": "marketing_node",
    "support_node": "support_node",
    "memory_node": "memory_node",
    "synthesizer_node": "synthesizer_node",
    "final_response_node": "final_response_node",  # Guardrail direct path
}


def build_graph():
    g = StateGraph(OpsState)

    g.add_node("supervisor", supervisor_node)
    g.add_node("sales_node", sales_node)
    g.add_node("inventory_node", inventory_node)
    g.add_node("marketing_node", marketing_node)
    g.add_node("support_node", support_node)
    g.add_node("memory_node", memory_node)
    g.add_node("synthesizer_node", synthesizer_node)
    g.add_node("reflection_node", reflection_node)
    g.add_node("retry_dispatch_node", retry_dispatch_node)
    g.add_node("final_response_node", final_response_node)

    g.set_entry_point("supervisor")
    g.add_conditional_edges("supervisor", route_to_agents, AGENT_PATH_MAP)

    for node in ["sales_node", "inventory_node", "marketing_node", "support_node", "memory_node"]:
        g.add_edge(node, "synthesizer_node")

    g.add_edge("synthesizer_node", "reflection_node")

    g.add_conditional_edges("reflection_node", route_after_reflection, {
        "retry_agents": "retry_dispatch_node",
        "final_response_node": "final_response_node",
    })

    g.add_conditional_edges("retry_dispatch_node", route_to_agents, AGENT_PATH_MAP)

    g.add_edge("final_response_node", END)

    return g.compile(checkpointer=MemorySaver())