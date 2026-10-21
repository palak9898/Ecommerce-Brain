from tools.access_control import restrict_to
from tools.identities import Agents
from data.generators.db_helpers import get_connection


@restrict_to(Agents.INVENTORY)
def get_stock_status(target_date: str, sku: str = None) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    query = """SELECT p.sku, p.name, s.stock_qty, s.status FROM inventory_snapshots s
               JOIN products p ON p.product_id = s.product_id WHERE s.date = %s"""
    params = [target_date]
    if sku:
        query += " AND p.sku = %s"
        params.append(sku)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [{"sku": r[0], "name": r[1], "stock_qty": r[2], "status": r[3]} for r in rows]


@restrict_to(Agents.INVENTORY)
def get_low_or_out_of_stock(target_date: str, low_stock_threshold: int = 20) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT p.sku, p.name, s.stock_qty, s.status FROM inventory_snapshots s
           JOIN products p ON p.product_id = s.product_id
           WHERE s.date = %s AND (s.status = 'out_of_stock' OR s.stock_qty <= %s)""",
        (target_date, low_stock_threshold),
    )
    rows = cur.fetchall()
    conn.close()
    return [{"sku": r[0], "name": r[1], "stock_qty": r[2], "status": r[3]} for r in rows]


@restrict_to(Agents.INVENTORY)
def get_funnel(target_date: str, sku: str = None) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    query = """SELECT p.sku, p.name, v.views, v.add_to_cart, v.purchases FROM product_views v
               JOIN products p ON p.product_id = v.product_id WHERE v.date = %s"""
    params = [target_date]
    if sku:
        query += " AND p.sku = %s"
        params.append(sku)
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [{"sku": r[0], "name": r[1], "views": r[2], "add_to_cart": r[3], "purchases": r[4],
             "conversion_rate": round(r[4] / r[2], 3) if r[2] else 0.0} for r in rows]


@restrict_to(Agents.INVENTORY)
def estimate_lost_sales(target_date: str, baseline_conversion: float = 0.05) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT p.sku, p.name, p.price, v.views, v.purchases
           FROM product_views v
           JOIN products p ON p.product_id = v.product_id
           JOIN inventory_snapshots s ON s.product_id = v.product_id AND s.date = v.date
           WHERE v.date = %s AND s.status = 'out_of_stock'""",
        (target_date,),
    )
    rows = cur.fetchall()
    conn.close()
    out = []
    for sku, name, price, views, purchases in rows:
        lost_units = max(views * baseline_conversion - purchases, 0)
        out.append({"sku": sku, "name": name, "estimated_lost_units": round(lost_units, 1),
                     "estimated_lost_revenue": round(lost_units * float(price), 2)})
    return out