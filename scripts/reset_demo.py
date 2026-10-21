import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from data.generators.db_helpers import get_connection
from data.generators.config import PRODUCTS, CAMPAIGNS
from data.generators.scenario_runner import build_all
from scripts.seed_db import run_schema, insert_products, insert_campaigns, link_campaign_products
from memory.incident_memory import seed_memory_from_historical_incidents

TABLES_IN_DEPENDENCY_ORDER = [
    "promotions", "actions_log", "incident_outcomes", "support_tickets", "incidents",
    "refunds", "complaints", "product_views", "order_items", "orders",
    "campaign_metrics", "campaign_products", "inventory_snapshots", "campaigns", "products",
]


def truncate_all(conn):
    cur = conn.cursor()
    for t in TABLES_IN_DEPENDENCY_ORDER:
        cur.execute(f"TRUNCATE TABLE {t} RESTART IDENTITY CASCADE")
    conn.commit()




def reset_qdrant():
    seed_memory_from_historical_incidents(recreate=True)


def main():
    conn = get_connection()
    print("Resetting Postgres to Day-0 seed state...")
    run_schema(conn)
    truncate_all(conn)
    products = insert_products(conn, PRODUCTS)
    campaigns = insert_campaigns(conn, CAMPAIGNS)
    link_campaign_products(conn, products, campaigns, CAMPAIGNS)
    build_all(conn, products, campaigns)
    conn.close()

    reset_qdrant()
    print("Reset complete. Demo state restored to Day-0.")


if __name__ == "__main__":
    main()