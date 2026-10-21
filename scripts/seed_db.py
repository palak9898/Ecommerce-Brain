import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from data.generators.config import PRODUCTS, CAMPAIGNS
from data.generators.db_helpers import get_connection
from data.generators.scenario_runner import build_all
from memory.incident_memory import seed_memory_from_historical_incidents


def run_schema(conn):
    path = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
    conn.cursor().execute(path.read_text())
    conn.commit()


def insert_products(conn, products):
    cur, out = conn.cursor(), []
    for p in products:
        cur.execute(
            """INSERT INTO products (sku, name, category, price, cost) VALUES (%s,%s,%s,%s,%s)
               ON CONFLICT (sku) DO UPDATE SET name=EXCLUDED.name RETURNING product_id""",
            (p["sku"], p["name"], p["category"], p["price"], p["cost"]),
        )
        out.append({**p, "product_id": cur.fetchone()[0]})
    conn.commit()
    return out


def insert_campaigns(conn, campaigns):
    cur, out = conn.cursor(), []
    for c in campaigns:
        cur.execute(
            """INSERT INTO campaigns (name, channel, daily_budget, start_date)
               VALUES (%s,%s,%s, CURRENT_DATE - INTERVAL '60 days')
               ON CONFLICT (name) DO UPDATE SET channel=EXCLUDED.channel RETURNING campaign_id""",
            (c["name"], c["channel"], c["daily_budget"]),
        )
        out.append({**c, "campaign_id": cur.fetchone()[0]})
    conn.commit()
    return out


def link_campaign_products(conn, products, campaigns, raw_campaigns):
    sku_to_id = {p["sku"]: p["product_id"] for p in products}
    name_to_id = {c["name"]: c["campaign_id"] for c in campaigns}
    cur = conn.cursor()
    for rc in raw_campaigns:
        for sku in rc.get("product_skus", []):
            cur.execute(
                "INSERT INTO campaign_products (campaign_id, product_id) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                (name_to_id[rc["name"]], sku_to_id[sku]),
            )
    conn.commit()


def main():
    conn = get_connection()
    print("Applying schema...")
    run_schema(conn)

    print("Inserting products & campaigns...")
    products = insert_products(conn, PRODUCTS)
    campaigns = insert_campaigns(conn, CAMPAIGNS)
    link_campaign_products(conn, products, campaigns, CAMPAIGNS)

    print("Building 4 weeks of synthetic data (Scenario A, B, C + Live)...")
    results = build_all(conn, products, campaigns)
    for key, r in results.items():
        print(f"  {key}: {r.get('incident_id')} [{r.get('start')} -> {r.get('end')}]")

    conn.close()
    print("Embedding historical incidents into Qdrant memory...")
    seed_memory_from_historical_incidents(recreate=True)
    print("Seeding complete.")


if __name__ == "__main__":
    main()