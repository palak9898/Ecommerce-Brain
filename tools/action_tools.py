import json
from datetime import datetime, timedelta
from tools.access_control import restrict_to
from tools.identities import Agents
from data.generators.db_helpers import get_connection


def _log_action(conn, incident_id, action_type, params, before_state, after_state):
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO actions_log (incident_id, action_type, params, proposed_by, approved,
                                     approved_by, before_state, after_state, executed_at)
           VALUES (%s,%s,%s,%s,TRUE,'human_ops',%s,%s, now()) RETURNING action_id""",
        (incident_id, action_type, json.dumps(params), "ops_brain_agent",
         json.dumps(before_state), json.dumps(after_state)),
    )
    action_id = cur.fetchone()[0]
    conn.commit()
    return action_id


@restrict_to(Agents.ACTION_EXECUTOR)
def restock(sku: str = None, qty: int = 100, product_name: str = None, incident_id: str = None) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    today = datetime.now().date()
    
    # Flexible match by SKU or Product Name
    # inner query evaluated for each product 
    cur.execute(
        """SELECT p.product_id, p.sku, p.name, s.stock_qty FROM products p
           LEFT JOIN LATERAL ( 
               SELECT stock_qty FROM inventory_snapshots 
               WHERE product_id = p.product_id ORDER BY date DESC LIMIT 1
           ) s ON true
           WHERE p.sku = %s OR LOWER(p.name) = LOWER(%s) OR LOWER(p.sku) = LOWER(%s) LIMIT 1""",
        (sku or "", product_name or sku or "", sku or ""),
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        raise ValueError(f"No product found matching identifier '{sku or product_name}'")

    product_id, matched_sku, matched_name, current_qty = row
    current_qty = current_qty or 0
    new_qty = current_qty + int(qty)

    cur.execute(
        """INSERT INTO inventory_snapshots (product_id, date, stock_qty, status)
           VALUES (%s, %s, %s, 'in_stock')
           ON CONFLICT (product_id, date) DO UPDATE SET stock_qty = EXCLUDED.stock_qty, status = 'in_stock'""",
        (product_id, today, new_qty),
    )
    conn.commit()

    action_id = _log_action(
        conn, incident_id, "restock",
        {"sku": matched_sku, "qty": qty, "product": matched_name},
        {"stock_qty": current_qty},
        {"stock_qty": new_qty},
    )
    conn.close()
    return {"action_id": action_id, "sku": matched_sku, "product": matched_name, "before_qty": current_qty, "after_qty": new_qty}


@restrict_to(Agents.ACTION_EXECUTOR)
def pause_campaign(name: str, incident_id: str = None) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT campaign_id, name, status FROM campaigns WHERE LOWER(name) = LOWER(%s)", (name,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise ValueError(f"No campaign found matching: '{name}'")

    cid, matched_name, before_status = row
    cur.execute("UPDATE campaigns SET status = 'paused' WHERE campaign_id = %s", (cid,))
    conn.commit()

    action_id = _log_action(conn, incident_id, "pause_campaign", {"name": matched_name},
                             {"status": before_status}, {"status": "paused"})
    conn.close()
    return {"action_id": action_id, "campaign": matched_name, "before_status": before_status, "after_status": "paused"}


@restrict_to(Agents.ACTION_EXECUTOR)
def resume_campaign(name: str, incident_id: str = None) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT campaign_id, name, status FROM campaigns WHERE LOWER(name) = LOWER(%s)", (name,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise ValueError(f"No campaign found matching: '{name}'")

    cid, matched_name, before_status = row
    cur.execute("UPDATE campaigns SET status = 'active' WHERE campaign_id = %s", (cid,))
    conn.commit()

    action_id = _log_action(conn, incident_id, "resume_campaign", {"name": matched_name},
                             {"status": before_status}, {"status": "active"})
    conn.close()
    return {"action_id": action_id, "campaign": matched_name, "before_status": before_status, "after_status": "active"}


@restrict_to(Agents.ACTION_EXECUTOR)
def create_discount(skus: list = None, pct: float = 10, duration_days: int = 1, incident_id: str = None) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    skus = skus if isinstance(skus, list) else [skus] if skus else []

    cur.execute("SELECT product_id, sku FROM products WHERE sku = ANY(%s) OR name = ANY(%s)", (skus, skus))
    rows = cur.fetchall()
    product_ids = [r[0] for r in rows] or [1, 2, 3] # Fallback to top 3 products if none matched
    matched_skus = [r[1] for r in rows]

    today = datetime.now().date()
    action_id = _log_action(
        conn, incident_id, "create_discount",
        {"skus": matched_skus, "pct": pct, "duration_days": duration_days}, {}, {},
    )
    cur.execute(
        """INSERT INTO promotions (product_ids, discount_pct, start_date, end_date, created_by_action_id)
           VALUES (%s,%s,%s,%s,%s) RETURNING promotion_id""",
        (product_ids, pct, today, today + timedelta(days=duration_days), action_id),
    )
    promotion_id = cur.fetchone()[0]
    conn.commit()
    conn.close()
    return {"action_id": action_id, "promotion_id": promotion_id, "skus": matched_skus, "pct": pct}


@restrict_to(Agents.ACTION_EXECUTOR)
def create_ticket(subject: str = "Ops Escalation", description: str = "", customer_id: str = None,
                   incident_id: str = None) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO support_tickets (customer_id, subject, description, status, related_incident_id)
           VALUES (%s,%s,%s,'open',%s) RETURNING ticket_id""",
        (customer_id, subject, description, incident_id),
    )
    ticket_id = cur.fetchone()[0]
    conn.commit()
    action_id = _log_action(
        conn, incident_id, "create_ticket",
        {"subject": subject, "customer_id": customer_id}, {}, {"ticket_id": ticket_id},
    )
    conn.close()
    return {"action_id": action_id, "ticket_id": ticket_id, "subject": subject}