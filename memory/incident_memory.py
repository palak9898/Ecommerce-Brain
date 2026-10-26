from qdrant_client.http import models as qmodels

from data.generators.db_helpers import get_connection
from memory.embeddings import embed_text  # convert text to vector 
from memory.qdrant_client import get_client, ensure_collection, COLLECTION_NAME
from memory.retrieval import incident_id_to_point_id

# qdrant point roughly consists of 1. id 2. vector 3. payload  
# This code takes resolved incidents from PostgreSQL, turns their complete story 
# (problem → cause → actions → outcome) into embeddings stored in Qdrant, and then 
# continuously adds newly resolved incidents 
# so future incidents can be compared against real past experience.
def _fetch_incident_record(conn, incident_id: str) -> dict | None:
    cur = conn.cursor()
    cur.execute(
        """SELECT incident_id, title, start_date, end_date, root_cause_category, description, status
           FROM incidents WHERE incident_id = %s""",
        (incident_id,),    # prevent from sql injection 
    )                      # get incident data
    row = cur.fetchone()
    if not row:
        return None
    record = {"incident_id": row[0], "title": row[1], "start_date": str(row[2]), "end_date": str(row[3]),
              "root_cause_category": row[4], "description": row[5], "status": row[6]}

    cur.execute(
        "SELECT action_type, params, executed_at FROM actions_log WHERE incident_id = %s ORDER BY executed_at",
        (incident_id,),       # to know what did we do about it and not just what happened 
    )
    record["actions"] = [{"action_type": r[0], "params": r[1], "executed_at": str(r[2])} for r in cur.fetchall()]

    cur.execute(
        "SELECT outcome_description, metric_recovered, recovery_days FROM incident_outcomes WHERE incident_id = %s",
        (incident_id,),    # what happened after we took action 
    )
    o = cur.fetchone()
    record["outcome"] = {"description": o[0], "metric_recovered": o[1], "recovery_days": o[2]} if o else None
    return record


def build_incident_document(record: dict) -> str:
    """Narrative text that gets embedded for similarity search."""
    actions_text = "; ".join(f"{a['action_type']}({a['params']})" for a in record.get("actions", [])) \
        or "No actions recorded"
    outcome_text = record["outcome"]["description"] if record.get("outcome") else "Outcome not recorded"
    return (
        f"Incident: {record['title']}\n"
        f"Root cause category: {record['root_cause_category']}\n"
        f"Period: {record['start_date']} to {record['end_date']}\n"
        f"Description: {record['description']}\n"
        f"Actions taken: {actions_text}\n"
        f"Outcome: {outcome_text}"
    )


def upsert_incident(incident_id: str):  # to update or add new version of incident 
    conn = get_connection()
    record = _fetch_incident_record(conn, incident_id)
    conn.close()
    if record is None:
        raise ValueError(f"Incident {incident_id} not found in Postgres")

    doc_text = build_incident_document(record)
    vector = embed_text(doc_text)   # create embeddings of text 

    get_client().upsert(
        collection_name=COLLECTION_NAME,
        points=[qmodels.PointStruct(
            id=incident_id_to_point_id(incident_id),
            vector=vector,
            payload={**record, "document": doc_text},  # actual info
        )],
    )


def seed_memory_from_historical_incidents(recreate: bool = True):
    """Embeds only the 3 RESOLVED historical incidents — never the live/unresolved one."""
    ensure_collection(recreate=recreate)   # to ensure qdrant collection exists 
    for incident_id in ["INC-A", "INC-B", "INC-C"]:
        upsert_incident(incident_id)
    print("Seeded Qdrant memory with 3 historical incidents.")


def record_and_embed_new_incident(incident_id, title, end_date, root_cause_category,
                                   description, outcome_description, metric_recovered, recovery_days):
    """
    Feedback loop (invoked by Phase 6 after a live incident is resolved via approved actions):
    marks the incident resolved in Postgres, then embeds it into long-term memory.
    """
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """UPDATE incidents SET title=%s, end_date=%s, root_cause_category=%s,
                                  description=%s, status='resolved' WHERE incident_id=%s""",
        (title, end_date, root_cause_category, description, incident_id),
    )
    cur.execute(
        """INSERT INTO incident_outcomes (incident_id, outcome_description, metric_recovered, recovery_days)
           VALUES (%s,%s,%s,%s)""",
        (incident_id, outcome_description, metric_recovered, recovery_days),
    )
    conn.commit()
    conn.close()

    upsert_incident(incident_id)
    print(f"Feedback loop: {incident_id} resolved and embedded into long-term memory.")