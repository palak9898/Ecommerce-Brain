import os
from functools import lru_cache
from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI

load_dotenv()

API_KEY = os.getenv("API_KEY")
AZURE_ENDPOINT = os.getenv("AZURE_ENDPOINT", "https://ai-proxy.lab.epam.com")
AZURE_API_VERSION = os.getenv("AZURE_API_VERSION", "2024-02-01")
REQUEST_TIMEOUT = float(os.getenv("LLM_TIMEOUT", "120.0"))  # 120 seconds default
MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "3"))

class LLMRole:
    SUPERVISOR = "supervisor"
    DOMAIN_AGENT = "domain_agent"
    MEMORY_AGENT = "memory_agent"
    SYNTHESIZER = "synthesizer"
    REFLECTION = "reflection"
    EVAL_JUDGE = "eval_judge"


_ROLE_MODEL_MAP = {
    LLMRole.SUPERVISOR: os.getenv("MODEL_SUPERVISOR", "gpt-4.1-mini-2025-04-14"),
    LLMRole.DOMAIN_AGENT: os.getenv("MODEL_DOMAIN_AGENT", "gpt-4.1-mini-2025-04-14"),
    LLMRole.MEMORY_AGENT: os.getenv("MODEL_MEMORY_AGENT", "gpt-4.1-mini-2025-04-14"),
    LLMRole.SYNTHESIZER: os.getenv("MODEL_SYNTHESIZER", "gpt-5-mini-2025-08-07-reasoning"),
    LLMRole.REFLECTION: os.getenv("MODEL_REFLECTION", "gpt-5-mini-2025-08-07-reasoning"),
    LLMRole.EVAL_JUDGE: os.getenv("MODEL_EVAL_JUDGE", "gpt-4.1-mini-2025-04-14"),
}

_ROLE_TEMPERATURE_MAP = {
    LLMRole.SUPERVISOR: 0.0,
    LLMRole.DOMAIN_AGENT: 0.1,
    LLMRole.MEMORY_AGENT: 0.1,
    LLMRole.SYNTHESIZER: None,
    LLMRole.REFLECTION: None,
    LLMRole.EVAL_JUDGE: 0.0,
}


@lru_cache(maxsize=None)
def get_llm(role: str) -> AzureChatOpenAI:
    """Cached AzureChatOpenAI instance per agent role."""
    if role not in _ROLE_MODEL_MAP:
        raise ValueError(f"Unknown LLM role: {role}")

    return AzureChatOpenAI(
        api_key=API_KEY,
        azure_endpoint=AZURE_ENDPOINT,
        azure_deployment=_ROLE_MODEL_MAP[role],
        api_version=AZURE_API_VERSION,
        temperature=_ROLE_TEMPERATURE_MAP.get(role, 0.1),
    )