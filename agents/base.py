from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from tools.access_control import agent_context, ToolAccessError


def run_tool_calling_loop(
        llm,
        tools,
        system_prompt: str,
        user_message: str,
        agent_identity: str,
        *,
        callbacks=None,
        max_iterations: int = 5,
    ):
        """
        Generic tool loop.
        Note: callbacks and max_iterations are keyword-only to prevent positional argument misplacement.
        """
        llm_with_tools = llm.bind_tools(tools)
        tools_by_name = {t.name: t for t in tools}
        messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_message)]
        trace = []

        # Build safe config dictionary
        config = {}  # something that gets automatically called when when some event occurs
        if callbacks is not None:
            if isinstance(callbacks, str):
                # If a string was passed by mistake, treat it as a tag, not a callback
                config["tags"] = [callbacks]
            elif isinstance(callbacks, list):
                # Filter out any non-handler items (e.g. strings or None)
                valid_handlers = [cb for cb in callbacks if cb is not None and not isinstance(cb, str)]
                if valid_handlers:
                    config["callbacks"] = valid_handlers

        with agent_context(agent_identity):
            for _ in range(max_iterations):
                ai_msg = llm_with_tools.invoke(messages, config=config if config else None)
                messages.append(ai_msg)

                if not ai_msg.tool_calls:
                    return ai_msg, trace

                for call in ai_msg.tool_calls:
                    tool = tools_by_name.get(call["name"])
                    if tool is None:
                        result = f"Error: unknown tool {call['name']}"
                    else:
                        try:
                            result = tool.invoke(call["args"])
                        except ToolAccessError as e:
                            result = f"Access denied: {e}"
                        except Exception as e:
                            result = f"Tool error: {e}"
                    trace.append({"tool": call["name"], "args": call["args"], "result": result})
                    messages.append(ToolMessage(content=str(result), tool_call_id=call["id"]))

        return messages[-1], trace
    