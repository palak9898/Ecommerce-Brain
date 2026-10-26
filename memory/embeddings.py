# memory/embeddings.py
import os
from functools import lru_cache
from dotenv import load_dotenv
from langchain_openai import AzureOpenAIEmbeddings

load_dotenv()

API_KEY = os.getenv("API_KEY")
AZURE_ENDPOINT = os.getenv("AZURE_ENDPOINT", "https://ai-proxy.lab.epam.com")
AZURE_API_VERSION = os.getenv("AZURE_API_VERSION", "2024-02-01")
EMBEDDING_DEPLOYMENT = os.getenv("EMBEDDING_DEPLOYMENT", "text-embedding-3-small-1")


@lru_cache(maxsize=1)
def get_embedding_model() -> AzureOpenAIEmbeddings:
    return AzureOpenAIEmbeddings(
        api_key=API_KEY,
        azure_endpoint=AZURE_ENDPOINT,
        azure_deployment=EMBEDDING_DEPLOYMENT,
        api_version=AZURE_API_VERSION,
    )


def embed_text(text: str) -> list[float]:
    """Generates 1536-dimensional embeddings via Azure OpenAI."""
    model = get_embedding_model()
    return model.embed_query(text)