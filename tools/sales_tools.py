from tools.access_control import restrict_to
from tools.identities import Agents
from data.generators.db_helpers import get_connection


def _pct_change(old, new): # for percentage change between two values 
    if old == 0:
        return None
    return round(((new - old) / old) * 100, 2)


@restrict_to(Agents.SALES)
def get_daily_metrics(start_date: str, end_date: str) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT order_date, COUNT(*), SUM(total_amount), ROUND(AVG(total_amount), 2)
           FROM orders WHERE order_date BETWEEN %s AND %s AND status != 'cancelled'
           GROUP BY order_date ORDER BY order_date""",
        (start_date, end_date),
    )
    rows = cur.fetchall()
    conn.close()
    return [{"date": str(r[0]), "order_count": r[1], "revenue": float(r[2] or 0), "aov": float(r[3] or 0)}
            for r in rows]


@restrict_to(Agents.SALES)
def compare_periods(period_a_start, period_a_end, period_b_start, period_b_end) -> dict: 
    # comparison of this month with last month 
    def agg(start, end):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """SELECT COUNT(*), COALESCE(SUM(total_amount),0), COALESCE(AVG(total_amount),0)
               FROM orders WHERE order_date BETWEEN %s AND %s AND status != 'cancelled'""",
            (start, end),
        )
        # coalesce means tells if sum(total amount) is null use 0
        row = cur.fetchone()
        conn.close()
        return {"order_count": row[0], "revenue": float(row[1]), "aov": float(row[2] or 0)}

    a, b = agg(period_a_start, period_a_end), agg(period_b_start, period_b_end)
    return {
        "period_a": a, "period_b": b,
        "revenue_change_pct": _pct_change(a["revenue"], b["revenue"]),
        "order_count_change_pct": _pct_change(a["order_count"], b["order_count"]),
        "aov_change_pct": _pct_change(a["aov"], b["aov"]),
    }


@restrict_to(Agents.SALES)
def get_top_products(target_date: str, limit: int = 5) -> list[dict]:
    # products with most revenue 
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT p.sku, p.name, SUM(oi.quantity), SUM(oi.quantity * oi.unit_price)
           FROM order_items oi
           JOIN orders o ON o.order_id = oi.order_id
           JOIN products p ON p.product_id = oi.product_id
           WHERE o.order_date = %s AND o.status != 'cancelled'
           GROUP BY p.sku, p.name ORDER BY 4 DESC LIMIT %s""",
        (target_date, limit),
    )
    rows = cur.fetchall()
    conn.close()
    return [{"sku": r[0], "name": r[1], "qty_sold": r[2], "revenue": float(r[3])} for r in rows]


@restrict_to(Agents.SALES)
def get_region_breakdown(target_date: str) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT region, COUNT(*), SUM(total_amount) FROM orders
           WHERE order_date = %s AND status != 'cancelled' GROUP BY region""",
        (target_date,),
    )
    rows = cur.fetchall()
    conn.close()
    return [{"region": r[0], "order_count": r[1], "revenue": float(r[2])} for r in rows]


@restrict_to(Agents.SALES)
def detect_anomaly(target_date: str, lookback_days: int = 14) -> dict:
    # Determine whether today's revenue is unusually high or low compared with recent history.
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT SUM(total_amount) FROM orders
           WHERE order_date BETWEEN %s::date - %s AND %s::date - 1 AND status != 'cancelled'
           GROUP BY order_date""",
        (target_date, lookback_days, target_date),
    )
    history = [float(r[0]) for r in cur.fetchall() if r[0] is not None]

    cur.execute(
        "SELECT COALESCE(SUM(total_amount),0) FROM orders WHERE order_date = %s AND status != 'cancelled'",
        (target_date,),
    )
    today_revenue = float(cur.fetchone()[0])
    conn.close()

    if len(history) < 3:
        return {"date": target_date, "today_revenue": today_revenue, "is_anomaly": None,
                "reason": "insufficient history"}

    mean = sum(history) / len(history)
    std = (sum((x - mean) ** 2 for x in history) / len(history)) ** 0.5 or 1
    z = (today_revenue - mean) / std
    return {"date": target_date, "today_revenue": today_revenue, "baseline_mean": round(mean, 2),
            "z_score": round(z, 2), "is_anomaly": abs(z) > 1.5}

def get_recent_executed_actions(limit: int = 5) -> list[dict]:
    """Get recent operational actions approved and executed."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT action_id, action_type, params, executed_at FROM actions_log ORDER BY executed_at DESC LIMIT %s", (limit,))
    rows = cur.fetchall()
    conn.close()
    return [{"action_id": r[0], "action": r[1], "params": r[2], "executed_at": str(r[3])} for r in rows]