import contextvars
from functools import wraps

current_agent = contextvars.ContextVar("current_agent", default=None)


class ToolAccessError(PermissionError):
    pass


class agent_context:
    """Context manager an agent node uses to declare its identity before calling tools."""
    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.token = None

    def __enter__(self):
        self.token = current_agent.set(self.agent_name)
        return self

    def __exit__(self, *exc):
        current_agent.reset(self.token)


def restrict_to(*allowed_agents):
    """Decorator enforcing only listed agent identities can execute this tool."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            caller = current_agent.get()
            if caller not in allowed_agents:
                raise ToolAccessError(
                    f"Access denied: '{func.__name__}' called by '{caller}', "
                    f"restricted to {allowed_agents}"
                )
            return func(*args, **kwargs)
        wrapper._allowed_agents = allowed_agents
        return wrapper
    return decorator