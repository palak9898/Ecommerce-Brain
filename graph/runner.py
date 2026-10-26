from graph.build_graph import build_graph
from observability.langfuse_client import langfuse, observe

_graph = build_graph()


@observe(name="ops_brain_turn")
def run_turn(thread_id: str, user_question: str, target_date: str) -> dict:
    if langfuse is not None and hasattr(langfuse, "update_current_trace"):
        try:
            langfuse.update_current_trace(session_id=thread_id, input=user_question)
        except Exception:
            pass

    config = {"configurable": {"thread_id": thread_id}}
    turn_input = {
        "thread_id": thread_id,
        "user_question": user_question,
        "target_date": target_date,
        "retry_count": 0,
        "direct_response": None,
        "proposed_actions": [],
    }
    result = _graph.invoke(turn_input, config=config)
    final_response = result["final_response"]

    if langfuse is not None and hasattr(langfuse, "update_current_trace"):
        try:
            langfuse.update_current_trace(
                output=final_response,
                tags=[final_response.get("intent", "unknown")],
            )
        except Exception:
            pass

    return final_response


def get_thread_state(thread_id: str) -> dict:
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = _graph.get_state(config)
    return snapshot.values if snapshot else {}