import random
from faker import Faker

fake = Faker()

CATEGORY_SHARE = {
    "Electronics": 0.30, "Fashion": 0.25, "Home": 0.20, "Beauty": 0.15, "Sports": 0.10,
}

def build_orders_for_day(conn, order_date, products, order_count, aov_mean, aov_std,
                          region_weights=None, product_weight_overrides=None, refund_rate=0.02):
    regions = region_weights or {"North": 0.3, "South": 0.3, "East": 0.2, "West": 0.2}
    by_category = {}
    for p in products:
        by_category.setdefault(p["category"], []).append(p)

    cur = conn.cursor()
    total_revenue = 0
    items_sold = {}
    order_ids_today = []

    for _ in range(order_count):
        region = random.choices(list(regions.keys()), weights=list(regions.values()))[0]
        customer_id = fake.uuid4()[:8]

        n_items = random.choices([1, 2, 3], weights=[0.6, 0.3, 0.1])[0]
        chosen = []
        for _ in range(n_items):
            cat = random.choices(list(CATEGORY_SHARE.keys()), weights=list(CATEGORY_SHARE.values()))[0]
            candidates = by_category[cat]   # get all products of a category 
            weights = [max((product_weight_overrides or {}).get(p["sku"], 1.0), 0.0) for p in candidates]
            if sum(weights) == 0:
                continue
            product = random.choices(candidates, weights=weights)[0]
            qty = random.choices([1, 2], weights=[0.85, 0.15])[0]
            chosen.append((product, qty))

        if not chosen:
            continue

        order_total = sum(p["price"] * q for p, q in chosen)
        cur.execute(
            """INSERT INTO orders (order_date, customer_id, region, total_amount, status)
               VALUES (%s, %s, %s, %s, 'completed') RETURNING order_id""",
            (order_date, customer_id, region, order_total),
        )
        order_id = cur.fetchone()[0]
        order_ids_today.append(order_id)
        total_revenue += order_total

        for product, qty in chosen:
            cur.execute(
                """INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                   VALUES (%s, %s, %s, %s)""",
                (order_id, product["product_id"], qty, product["price"]),
            )
            items_sold[product["sku"]] = items_sold.get(product["sku"], 0) + qty

    refund_count = int(len(order_ids_today) * refund_rate)
    for oid in random.sample(order_ids_today, refund_count) if order_ids_today else []:
        cur.execute("SELECT total_amount FROM orders WHERE order_id = %s", (oid,))
        amount = cur.fetchone()[0]
        cur.execute(
            """INSERT INTO refunds (order_id, date, reason, amount) VALUES (%s, %s, %s, %s)""",
            (oid, order_date, random.choice(["damaged", "wrong_item", "changed_mind", "quality_issue"]), amount),
        )
        cur.execute("UPDATE orders SET status = 'refunded' WHERE order_id = %s", (oid,))

    conn.commit()
    return {"order_count": len(order_ids_today), "revenue": total_revenue,
            "refund_count": refund_count, "items_sold": items_sold}


def build_inventory_snapshot(conn, snapshot_date, products, stock_overrides=None):
    stock_overrides = stock_overrides or {}
    cur = conn.cursor()
    for p in products:
        qty, status = stock_overrides.get(p["sku"], (random.randint(50, 300), "in_stock"))
        cur.execute(
            """INSERT INTO inventory_snapshots (product_id, date, stock_qty, status)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (product_id, date) DO UPDATE
               SET stock_qty = EXCLUDED.stock_qty, status = EXCLUDED.status""",
            (p["product_id"], snapshot_date, qty, status),
        )
    conn.commit()


def build_product_views(conn, view_date, products, items_sold, conversion_overrides=None):
    conversion_overrides = conversion_overrides or {}
    cur = conn.cursor()
    for p in products:
        purchases = items_sold.get(p["sku"], 0)
        conv_rate = conversion_overrides.get(p["sku"], 0.05)
        if conv_rate > 0:
            views = max(int(purchases / conv_rate), random.randint(50, 200))
        else:
            views, purchases = random.randint(300, 600), 0  # stock-out: traffic exists, purchases forced to 0
        add_to_cart = int(views * random.uniform(0.15, 0.25))
        cur.execute(
            """INSERT INTO product_views (product_id, date, views, add_to_cart, purchases)
               VALUES (%s, %s, %s, %s, %s)
               ON CONFLICT (product_id, date) DO UPDATE
               SET views = EXCLUDED.views, add_to_cart = EXCLUDED.add_to_cart, purchases = EXCLUDED.purchases""",
            (p["product_id"], view_date, views, add_to_cart, purchases),
        )
    conn.commit()


def build_campaign_metrics(conn, metric_date, campaigns, status_overrides=None, spend_multiplier_overrides=None):
    status_overrides = status_overrides or {}
    spend_multiplier_overrides = spend_multiplier_overrides or {}
    cur = conn.cursor()
    for c in campaigns:
        status = status_overrides.get(c["name"], "active")
        if status == "paused":
            impressions, clicks, spend, conversions = 0, 0, 0, 0
        else:
            mult = spend_multiplier_overrides.get(c["name"], 1.0)
            impressions = int(random.randint(8000, 15000) * mult)
            clicks = int(impressions * random.uniform(0.02, 0.05))
            spend = round(c["daily_budget"] * mult * random.uniform(0.85, 1.0), 2)
            conversions = int(clicks * random.uniform(0.03, 0.08))
        cur.execute(
            """INSERT INTO campaign_metrics (campaign_id, date, impressions, clicks, spend, conversions)
               VALUES (%s, %s, %s, %s, %s, %s)
               ON CONFLICT (campaign_id, date) DO UPDATE
               SET impressions=EXCLUDED.impressions, clicks=EXCLUDED.clicks,
                   spend=EXCLUDED.spend, conversions=EXCLUDED.conversions""",
            (c["campaign_id"], metric_date, impressions, clicks, spend, conversions),
        )
        cur.execute("UPDATE campaigns SET status = %s WHERE campaign_id = %s", (status, c["campaign_id"]))
    conn.commit()


def build_complaints(conn, complaint_date, products, baseline_range=(0, 2),
                      spike_category=None, spike_count=0, spike_product_sku=None):
    cur = conn.cursor()
    categories = ["item_unavailable", "delivery_delay", "product_quality", "checkout_error", "payment_failed"]
    for _ in range(random.randint(*baseline_range)):
        cur.execute(
            """INSERT INTO complaints (date, customer_id, product_id, category, description, sentiment)
               VALUES (%s, %s, %s, %s, %s, 'negative')""",
            (complaint_date, fake.uuid4()[:8], None, random.choice(categories), fake.sentence()),
        )
    if spike_category and spike_count:
        product_id = None
        if spike_product_sku:
            match = next((p for p in products if p["sku"] == spike_product_sku), None)
            product_id = match["product_id"] if match else None
        for _ in range(spike_count):
            cur.execute(
                """INSERT INTO complaints (date, customer_id, product_id, category, description, sentiment)
                   VALUES (%s, %s, %s, %s, %s, 'negative')""",
                (complaint_date, fake.uuid4()[:8], product_id, spike_category,
                 f"Issue reported: {spike_category.replace('_', ' ')}"),
            )
    conn.commit()