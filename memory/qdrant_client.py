# In memory/qdrant_client.py
import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient # python client to communicate with qdrant server 
from qdrant_client.http import models as qmodels

load_dotenv()

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "incidents_memory")
VECTOR_SIZE = int(os.getenv("VECTOR_SIZE", "1536"))  # 1536 for text-embedding-3-small

_client = None


def get_client():
    global _client
    if _client is None:
        _client = QdrantClient(url=QDRANT_URL)  # lazy initialization and reuse 
    return _client


def ensure_collection(recreate: bool = False):
    client = get_client()
    exists = client.collection_exists(COLLECTION_NAME)
    if recreate and exists:
        client.delete_collection(COLLECTION_NAME)
        exists = False
    if not exists:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=qmodels.VectorParams(size=VECTOR_SIZE, distance=qmodels.Distance.COSINE),
        )