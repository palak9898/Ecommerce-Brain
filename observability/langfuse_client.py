import os
from dotenv import load_dotenv

load_dotenv()

# Langfuse v3 / v2 compatibility import for CallbackHandler
try:
    from langfuse.langchain import CallbackHandler
except ImportError:
    try:
        from langfuse.callback import CallbackHandler
    except ImportError:
        CallbackHandler = None

try:
    from langfuse import get_client, observe
    langfuse = get_client()
except Exception:
    langfuse = None
    # No-op decorator fallback if Langfuse is not initialized
    def observe(*args, **kwargs):
        def decorator(f):
            return f
        return decorator


def get_callback_handler():
    """Returns a fresh CallbackHandler instance or None if not available."""
    if CallbackHandler is not None:
        try:
            return CallbackHandler()
        except Exception:
            return None
    return None


def flush():
    """Force-send buffered events."""
    if langfuse is not None and hasattr(langfuse, "flush"):
        try:
            langfuse.flush()
        except Exception:
            pass