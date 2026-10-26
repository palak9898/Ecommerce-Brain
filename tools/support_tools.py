from tools.access_control import restrict_to
from tools.identities import Agents
from data.generators.db_helpers import get_connection


@restrict_to(Agents.SUPPORT)
def get_complaints(target_date: str, category: str = None) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    query = "SELECT complaint_id, category, description, product_id FROM complaints WHERE date = %s"
    params = [target_date]
    if category:
        query += " AND category = %s"
        params.append(category)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [{"complaint_id": r[0], "category": r[1], "description": r[2], "product_id": r[3]} for r in rows]


@restrict_to(Agents.SUPPORT)
def get_complaint_trend(start_date: str, end_date: str) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT date, category, COUNT(*) FROM complaints
           WHERE date BETWEEN %s AND %s GROUP BY date, category ORDER BY date""",
        (start_date, end_date),
    )
    rows = cur.fetchall()
    conn.close()
    return [{"date": str(r[0]), "category": r[1], "count": r[2]} for r in rows]


@restrict_to(Agents.SUPPORT)
def get_refund_rate(target_date: str) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM orders WHERE order_date = %s", (target_date,))
    total = cur.fetchone()[0] or 0
    cur.execute("SELECT COUNT(*) FROM refunds WHERE date = %s", (target_date,))
    refunds = cur.fetchone()[0] or 0
    conn.close()
    return {"date": target_date, "total_orders": total, "refund_count": refunds,
            "refund_rate": round(refunds / total, 3) if total else 0.0}


@restrict_to(Agents.SUPPORT)
def get_dominant_complaint_category(target_date: str) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT category, COUNT(*) AS cnt FROM complaints WHERE date = %s
           GROUP BY category ORDER BY cnt DESC LIMIT 1""",
        (target_date,),
    )
    row = cur.fetchone()
    conn.close()
    return {"date": target_date, "dominant_category": row[0] if row else None, "count": row[1] if row else 0}

@restrict_to(Agents.SUPPORT)
def get_support_tickets(status: str = "open") -> list[dict]:
    """Get all support tickets filtered by status (open/closed)."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT ticket_id, subject, description, status, created_at FROM support_tickets WHERE status = %s", (status,)) # status, is one element tuple 
    # For database parameter passing, the driver expects a sequence of parameters.
    rows = cur.fetchall()
    conn.close()
    return [{"ticket_id": r[0], "subject": r[1], "description": r[2], "status": r[3], "created_at": str(r[4])} for r in rows]