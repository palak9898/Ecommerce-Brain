from tools.access_control import restrict_to
from tools.identities import Agents
from data.generators.db_helpers import get_connection


@restrict_to(Agents.MARKETING)
def get_campaign_status() -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name, channel, status, daily_budget FROM campaigns")
    rows = cur.fetchall()
    conn.close()
    return [{"name": r[0], "channel": r[1], "status": r[2], "daily_budget": float(r[3])} for r in rows]


@restrict_to(Agents.MARKETING)
def get_campaign_metrics(campaign_name: str, start_date: str, end_date: str) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT m.date, m.impressions, m.clicks, m.spend, m.conversions
           FROM campaign_metrics m JOIN campaigns c ON c.campaign_id = m.campaign_id
           WHERE c.name = %s AND m.date BETWEEN %s AND %s ORDER BY m.date""",
        (campaign_name, start_date, end_date),
    )
    rows = cur.fetchall()
    conn.close()
    return [{"date": str(r[0]), "impressions": r[1], "clicks": r[2], "spend": float(r[3]),
             "conversions": r[4]} for r in rows]


@restrict_to(Agents.MARKETING)
def get_paused_or_underperforming(target_date: str, drop_threshold_pct: float = 30.0) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT campaign_id, name, status FROM campaigns")
    campaigns = cur.fetchall()
    flagged = []
    for campaign_id, name, status in campaigns:
        if status == "paused":
            flagged.append({"name": name, "reason": "paused"})
            continue
        cur.execute(
            """SELECT AVG(conversions) FROM campaign_metrics
               WHERE campaign_id = %s AND date BETWEEN %s::date - 7 AND %s::date - 1""",
            (campaign_id, target_date, target_date),
        )
        baseline = cur.fetchone()[0] or 0
        cur.execute(
            "SELECT conversions FROM campaign_metrics WHERE campaign_id = %s AND date = %s",
            (campaign_id, target_date),
        )
        row = cur.fetchone()
        today_conv = row[0] if row else 0
        if baseline > 0:
            drop_pct = ((baseline - today_conv) / baseline) * 100
            if drop_pct >= drop_threshold_pct:
                flagged.append({"name": name, "reason": "underperforming",
                                 "baseline_conversions": round(baseline, 1),
                                 "today_conversions": today_conv, "drop_pct": round(drop_pct, 1)})
    conn.close()
    return flagged


@restrict_to(Agents.MARKETING)
def get_channel_performance(target_date: str) -> list[dict]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT c.channel, SUM(m.spend), SUM(m.conversions), SUM(m.clicks)
           FROM campaign_metrics m JOIN campaigns c ON c.campaign_id = m.campaign_id
           WHERE m.date = %s GROUP BY c.channel""",
        (target_date,),
    )
    rows = cur.fetchall()
    conn.close()
    return [{"channel": r[0], "spend": float(r[1] or 0), "conversions": r[2] or 0, "clicks": r[3] or 0}
            for r in rows]


@restrict_to(Agents.MARKETING)
def get_products_with_active_campaigns() -> list[str]:
    """Cross-domain correlation input: SKUs currently targeted by an active campaign."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT DISTINCT p.sku FROM campaign_products cp
           JOIN campaigns c ON c.campaign_id = cp.campaign_id
           JOIN products p ON p.product_id = cp.product_id
           WHERE c.status = 'active'"""
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]