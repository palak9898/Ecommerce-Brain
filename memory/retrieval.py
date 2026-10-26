import hashlib   # convert incident id to integer id 
from qdrant_client.http import models as qmodels

from tools.access_control import restrict_to
from tools.identities import Agents
from memory.embeddings import embed_text
from memory.qdrant_client import get_client, COLLECTION_NAME


def incident_id_to_point_id(incident_id: str) -> int:
    return int(hashlib.sha1(incident_id.encode()).hexdigest(), 16) % (10 ** 12)
# create sha1 hash and convert hash to hexadecimal string and then to integer 

@restrict_to(Agents.MEMORY)
def retrieve_similar_incidents(
    query_text: str,
    top_k: int = 3,
    root_cause_category: str = None,
    exclude_incident_id: str = None,
) -> list[dict]:
    """Hybrid vector + filter retrieval from Qdrant."""
    client = get_client()
    query_vector = embed_text(query_text)

    must = []
    if root_cause_category and root_cause_category.lower() not in ("unknown", "mixed", "none"):
        must.append(
            qmodels.FieldCondition(
                key="root_cause_category",
                match=qmodels.MatchValue(value=root_cause_category.lower()),
            )
        )
    must_not = []
    if exclude_incident_id:
        must_not.append(
            qmodels.FieldCondition(
                key="incident_id",
                match=qmodels.MatchValue(value=exclude_incident_id),
            )
        )

    query_filter = qmodels.Filter(must=must or None, must_not=must_not or None) if (must or must_not) else None

    try:
        # Use query_points (modern Qdrant) or search fallback
        if hasattr(client, "query_points"):   # does qdrant client support query_points
            results = client.query_points(
                collection_name=COLLECTION_NAME,
                query=query_vector,
                query_filter=query_filter,
                limit=top_k,
            ).points
        else:
            results = client.search(
                collection_name=COLLECTION_NAME,
                query_vector=query_vector,
                query_filter=query_filter,
                limit=top_k,
            )
    except Exception as e:
        # Fallback without filter if filter syntax caused an issue
        results = client.search(
            collection_name=COLLECTION_NAME,
            query_vector=query_vector,
            limit=top_k,
        )

    out = []
    for r in results:
        payload = getattr(r, "payload", {}) or {}  # get payload attribute if doesnt exits use {}
        out.append(
            {
                "incident_id": payload.get("incident_id", "UNKNOWN"),  # payload contains incident info
                "title": payload.get("title", ""),
                "root_cause_category": payload.get("root_cause_category", ""),
                "start_date": payload.get("start_date", ""),
                "end_date": payload.get("end_date", ""),
                "actions": payload.get("actions", []),
                "outcome": payload.get("outcome", {}),
                "similarity_score": round(getattr(r, "score", 0.0), 3),
            }
        )
    return out