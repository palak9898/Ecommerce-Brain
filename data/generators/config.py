import random
from faker import Faker

SEED = 42
random.seed(SEED)
Faker.seed(SEED)
fake = Faker()

REGIONS = ["North", "South", "East", "West"]

PRODUCTS = [
    {"sku": "ELEC-001", "name": "Wireless Earbuds Pro", "category": "Electronics", "price": 2999, "cost": 1800},
    {"sku": "ELEC-002", "name": "Smart Watch X", "category": "Electronics", "price": 4999, "cost": 3000},
    {"sku": "ELEC-003", "name": "Bluetooth Speaker Mini", "category": "Electronics", "price": 1499, "cost": 900},
    {"sku": "FASH-001", "name": "Men's Running Shoes", "category": "Fashion", "price": 2499, "cost": 1400},
    {"sku": "FASH-002", "name": "Women's Yoga Pants", "category": "Fashion", "price": 1299, "cost": 700},
    {"sku": "FASH-003", "name": "Denim Jacket", "category": "Fashion", "price": 1999, "cost": 1100},
    {"sku": "HOME-001", "name": "Non-stick Cookware Set", "category": "Home", "price": 3499, "cost": 2200},
    {"sku": "HOME-002", "name": "LED Desk Lamp", "category": "Home", "price": 899, "cost": 450},
    {"sku": "HOME-003", "name": "Memory Foam Pillow", "category": "Home", "price": 799, "cost": 400},
    {"sku": "BEAU-001", "name": "Organic Face Serum", "category": "Beauty", "price": 1199, "cost": 600},
    {"sku": "BEAU-002", "name": "Herbal Shampoo", "category": "Beauty", "price": 499, "cost": 220},
    {"sku": "BEAU-003", "name": "Lip Balm Combo", "category": "Beauty", "price": 299, "cost": 120},
    {"sku": "SPRT-001", "name": "Fitness Resistance Bands", "category": "Sports", "price": 699, "cost": 300},
    {"sku": "SPRT-002", "name": "Yoga Mat Premium", "category": "Sports", "price": 1099, "cost": 550},
    {"sku": "SPRT-003", "name": "Protein Shaker Bottle", "category": "Sports", "price": 399, "cost": 150},
]

CAMPAIGNS = [
    {"name": "Festive Sale", "channel": "email", "daily_budget": 5000,
     "product_skus": ["ELEC-001", "ELEC-002", "ELEC-003"]},
    {"name": "Diwali Flash Deals", "channel": "paid_social", "daily_budget": 8000,
     "product_skus": ["FASH-001", "FASH-002", "FASH-003", "HOME-001"]},
    {"name": "Monsoon Fashion Push", "channel": "paid_search", "daily_budget": 4000,
     "product_skus": ["FASH-001", "FASH-002", "FASH-003"]},
    {"name": "Beauty Essentials Promo", "channel": "email", "daily_budget": 3000,
     "product_skus": ["BEAU-001", "BEAU-002", "BEAU-003"]},
    {"name": "Fitness Week", "channel": "paid_social", "daily_budget": 3500,
     "product_skus": ["SPRT-001", "SPRT-002", "SPRT-003", "ELEC-002"]},
]

BASELINE_DAILY_ORDERS = 120
BASELINE_AOV = 1500
BASELINE_AOV_STD = 300
BASELINE_REFUND_RATE = 0.02