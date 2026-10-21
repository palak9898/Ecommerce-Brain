import json
from datetime import date, timedelta

from .config import PRODUCTS, CAMPAIGNS, BASELINE_DAILY_ORDERS, BASELINE_AOV, BASELINE_AOV_STD, BASELINE_REFUND_RATE
from .day_builder import (
    build_orders_for_day, build_inventory_snapshot, build_product_views,
    build_campaign_metrics, build_complaints,
)

TODAY = date.today()
days_ago = lambda n: TODAY - timedelta(days=n)

SCENARIO_WEEKS = {
    "scenario_a": [days_ago(n) for n in range(49, 42, -1)],
    "scenario_b": [days_ago(n) for n in range(35, 28, -1)],
    "scenario_c": [days_ago(n) for n in range(21, 14, -1)],
    "live":        [days_ago(n) for n in range(7, 0, -1)],   # week[6] == "yesterday"
}


def build_baseline_day(conn, products, campaigns, day_date):
    result = build_orders_for_day(conn, day_date, products, BASELINE_DAILY_ORDERS,
                                   BASELINE_AOV, BASELINE_AOV_STD, refund_rate=BASELINE_REFUND_RATE)
    build_inventory_snapshot(conn, day_date, products)
    build_product_views(conn, day_date, products, result["items_sold"])
    build_campaign_metrics(conn, day_date, campaigns)
    build_complaints(conn, day_date, products)
    return result


def build_scenario_a(conn, products, campaigns):
    """Inventory-driven: Wireless Earbuds Pro stock-out while Festive Sale campaign keeps driving traffic."""
    week = SCENARIO_WEEKS["scenario_a"]
    for i, d in enumerate(week):
        if i in (4, 5):
            r = build_orders_for_day(conn, d, products, int(BASELINE_DAILY_ORDERS * 0.75),
                                      BASELINE_AOV, BASELINE_AOV_STD,
                                      product_weight_overrides={"ELEC-001": 0.0}, refund_rate=BASELINE_REFUND_RATE)
            build_inventory_snapshot(conn, d, products, stock_overrides={"ELEC-001": (0, "out_of_stock")})
            build_product_views(conn, d, products, r["items_sold"], conversion_overrides={"ELEC-001": 0.0})
            build_campaign_metrics(conn, d, campaigns)
            build_complaints(conn, d, products, spike_category="item_unavailable",
                              spike_count=4, spike_product_sku="ELEC-001")
        elif i == 6:
            r = build_orders_for_day(conn, d, products, int(BASELINE_DAILY_ORDERS * 0.95),
                                      BASELINE_AOV, BASELINE_AOV_STD, refund_rate=BASELINE_REFUND_RATE)
            build_inventory_snapshot(conn, d, products, stock_overrides={"ELEC-001": (180, "in_stock")})
            build_product_views(conn, d, products, r["items_sold"])
            build_campaign_metrics(conn, d, campaigns)
            build_complaints(conn, d, products)
        else:
            build_baseline_day(conn, products, campaigns, d)

    return {
        "incident_id": "INC-A", "root_cause": "inventory", "start": week[4], "end": week[6],
        "title": "Wireless Earbuds Pro stock-out during Festive Sale",
        "description": ("Top-selling SKU ELEC-001 went out of stock while the Festive Sale campaign kept driving "
                         "traffic to its page, causing a ~25% order volume drop and item-unavailable complaints."),
        "actions": [
            {"action_type": "pause_campaign", "params": {"name": "Festive Sale"}, "date": week[4]},
            {"action_type": "restock", "params": {"sku": "ELEC-001", "qty": 200}, "date": week[5]},
        ],
        "outcome": {"metric_recovered": True, "recovery_days": 1,
                    "description": "Sales recovered to baseline by Day7 after restock and campaign pause."},
    }


def build_scenario_b(conn, products, campaigns):
    """Marketing-driven: Diwali Flash Deals auto-paused on budget exhaustion."""
    week = SCENARIO_WEEKS["scenario_b"]
    for i, d in enumerate(week):
        if i == 4:
            r = build_orders_for_day(conn, d, products, int(BASELINE_DAILY_ORDERS * 0.70),
                                      BASELINE_AOV, BASELINE_AOV_STD, refund_rate=BASELINE_REFUND_RATE)
            build_inventory_snapshot(conn, d, products)
            build_product_views(conn, d, products, r["items_sold"])
            build_campaign_metrics(conn, d, campaigns, status_overrides={"Diwali Flash Deals": "paused"})
            build_complaints(conn, d, products)
        elif i == 5:
            r = build_orders_for_day(conn, d, products, int(BASELINE_DAILY_ORDERS * 0.80),
                                      BASELINE_AOV, BASELINE_AOV_STD, refund_rate=BASELINE_REFUND_RATE)
            build_inventory_snapshot(conn, d, products)
            build_product_views(conn, d, products, r["items_sold"])
            build_campaign_metrics(conn, d, campaigns, status_overrides={"Diwali Flash Deals": "paused"})
            build_complaints(conn, d, products)
        elif i == 6:
            r = build_orders_for_day(conn, d, products, int(BASELINE_DAILY_ORDERS * 0.95),
                                      BASELINE_AOV, BASELINE_AOV_STD, refund_rate=BASELINE_REFUND_RATE)
            build_inventory_snapshot(conn, d, products)
            build_product_views(conn, d, products, r["items_sold"])
            build_campaign_metrics(conn, d, campaigns)
            build_complaints(conn, d, products)
        else:
            build_baseline_day(conn, products, campaigns, d)

    return {
        "incident_id": "INC-B", "root_cause": "marketing", "start": week[4], "end": week[6],
        "title": "Diwali Flash Deals campaign auto-paused on budget exhaustion",
        "description": ("Primary paid-social campaign hit its budget cap and auto-paused, cutting order volume "
                         "~30% with AOV unaffected. No inventory or support anomalies."),
        "actions": [
            {"action_type": "create_discount",
             "params": {"skus": ["FASH-001", "FASH-002", "HOME-001"], "pct": 10}, "date": week[5]},
            {"action_type": "resume_campaign", "params": {"name": "Diwali Flash Deals"}, "date": week[6]},
        ],
        "outcome": {"metric_recovered": True, "recovery_days": 2,
                    "description": "Resuming the campaign plus a 10% flash discount recovered ~70% of lost sales."},
    }


def build_scenario_c(conn, products, campaigns):
    """Support-driven: checkout/payment bug spikes complaints & refunds."""
    week = SCENARIO_WEEKS["scenario_c"]
    for i, d in enumerate(week):
        if i in (4, 5):
            r = build_orders_for_day(conn, d, products, int(BASELINE_DAILY_ORDERS * 0.80),
                                      BASELINE_AOV, BASELINE_AOV_STD, refund_rate=0.08)
            build_inventory_snapshot(conn, d, products)
            build_product_views(conn, d, products, r["items_sold"],
                                 conversion_overrides={p["sku"]: 0.03 for p in products})
            build_campaign_metrics(conn, d, campaigns)
            build_complaints(conn, d, products, spike_category="checkout_error", spike_count=15)
        elif i == 6:
            r = build_orders_for_day(conn, d, products, int(BASELINE_DAILY_ORDERS * 0.90),
                                      BASELINE_AOV, BASELINE_AOV_STD, refund_rate=0.04)
            build_inventory_snapshot(conn, d, products)
            build_product_views(conn, d, products, r["items_sold"])
            build_campaign_metrics(conn, d, campaigns)
            build_complaints(conn, d, products, spike_category="checkout_error", spike_count=3)
        else:
            build_baseline_day(conn, products, campaigns, d)

    return {
        "incident_id": "INC-C", "root_cause": "support", "start": week[4], "end": week[6],
        "title": "Checkout/payment bug causing failed transactions",
        "description": ("A checkout bug spiked 'checkout_error' complaints and refund rate (~8% vs 2% baseline) "
                         "while traffic and inventory stayed normal."),
        "actions": [
            {"action_type": "create_ticket",
             "params": {"subject": "Checkout payment failures - escalate to eng"}, "date": week[4]},
            {"action_type": "create_discount", "params": {"skus": "affected_customers", "pct": 15}, "date": week[5]},
        ],
        "outcome": {"metric_recovered": True, "recovery_days": 2,
                    "description": "Complaints dropped after ticket escalation + goodwill discount; "
                                    "full recovery took 2 days."},
    }


def build_live_week(conn, products, campaigns):
    """UNRESOLVED mixed-cause: Smart Watch X stock-out + secondary delivery-delay complaint spike on Day7 ('yesterday')."""
    week = SCENARIO_WEEKS["live"]
    for i, d in enumerate(week):
        if i == 5:
            r = build_orders_for_day(conn, d, products, int(BASELINE_DAILY_ORDERS * 0.95),
                                      BASELINE_AOV, BASELINE_AOV_STD, refund_rate=BASELINE_REFUND_RATE)
            build_inventory_snapshot(conn, d, products, stock_overrides={"ELEC-002": (8, "low_stock")})
            build_product_views(conn, d, products, r["items_sold"])
            build_campaign_metrics(conn, d, campaigns)
            build_complaints(conn, d, products)
        elif i == 6:
            r = build_orders_for_day(conn, d, products, int(BASELINE_DAILY_ORDERS * 0.78),
                                      BASELINE_AOV, BASELINE_AOV_STD,
                                      product_weight_overrides={"ELEC-002": 0.0}, refund_rate=BASELINE_REFUND_RATE)
            build_inventory_snapshot(conn, d, products, stock_overrides={"ELEC-002": (0, "out_of_stock")})
            build_product_views(conn, d, products, r["items_sold"], conversion_overrides={"ELEC-002": 0.0})
            build_campaign_metrics(conn, d, campaigns)
            build_complaints(conn, d, products, spike_category="delivery_delay", spike_count=6)
        else:
            build_baseline_day(conn, products, campaigns, d)

    return {"incident_id": "INC-LIVE", "root_cause": "unknown", "start": week[5], "end": week[6],
            "title": "Live unresolved incident"}


def persist_incident_record(conn, record, status="resolved"):
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO incidents (incident_id, title, start_date, end_date, root_cause_category, description, status)
           VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (incident_id) DO NOTHING""",
        (record["incident_id"], record.get("title"), record["start"], record["end"],
         record.get("root_cause"), record.get("description"), status),
    )
    for action in record.get("actions", []):
        cur.execute(
            """INSERT INTO actions_log (incident_id, action_type, params, proposed_by, approved, approved_by, executed_at)
               VALUES (%s,%s,%s,%s,TRUE,'human_ops',%s)""",
            (record["incident_id"], action["action_type"], json.dumps(action["params"]),
             "ops_brain_agent", action["date"]),
        )
    outcome = record.get("outcome")
    if outcome:
        cur.execute(
            """INSERT INTO incident_outcomes (incident_id, outcome_description, metric_recovered, recovery_days)
               VALUES (%s,%s,%s,%s)""",
            (record["incident_id"], outcome["description"], outcome["metric_recovered"], outcome["recovery_days"]),
        )
    conn.commit()


def build_all(conn, products, campaigns):
    results = {}
    for key, builder in [("scenario_a", build_scenario_a), ("scenario_b", build_scenario_b),
                          ("scenario_c", build_scenario_c)]:
        results[key] = builder(conn, products, campaigns)
        persist_incident_record(conn, results[key])

    results["live"] = build_live_week(conn, products, campaigns)
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO incidents (incident_id, title, start_date, end_date, root_cause_category, description, status)
           VALUES (%s,%s,%s,%s,%s,%s,'open') ON CONFLICT (incident_id) DO NOTHING""",
        (results["live"]["incident_id"], results["live"]["title"], results["live"]["start"],
         results["live"]["end"], results["live"]["root_cause"], "Unresolved - pending live diagnosis."),
    )
    conn.commit()
    return results