
from datetime import date, timedelta

YESTERDAY = (date.today() - timedelta(days=1)).isoformat()

EVAL_CASES = [
    {"id": "sales_01", "category": "sales_revenue", "question": "Why did sales drop yesterday?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic",
     "expected_agents_subset": ["sales", "inventory"], "expected_root_cause_category": ["inventory", "mixed"],
     "ground_truth": "Smart Watch X (ELEC-002) went out of stock yesterday while campaigns stayed healthy; "
                      "a secondary delivery-delay complaint spike also occurred."},

    {"id": "sales_02", "category": "sales_revenue", "question": "Compare yesterday's sales with last week.",
     "target_date": YESTERDAY, "expected_intent": "diagnostic", "expected_agents_subset": ["sales"],
     "expected_root_cause_category": None,
     "ground_truth": "Yesterday's order volume and revenue were lower than the prior week's baseline."},

    {"id": "sales_03", "category": "sales_revenue", "question": "Was the drop due to fewer orders or lower order value?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic", "expected_agents_subset": ["sales"],
     "expected_root_cause_category": None,
     "ground_truth": "The drop was primarily due to fewer orders (volume), not a lower average order value."},

    {"id": "inventory_01", "category": "inventory_supply", "question": "Were any top-selling products out of stock yesterday?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic", "expected_agents_subset": ["inventory"],
     "expected_root_cause_category": None, "ground_truth": "Smart Watch X (ELEC-002) was out of stock yesterday."},

    {"id": "inventory_02", "category": "inventory_supply", "question": "Did inventory issues impact conversions?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic", "expected_agents_subset": ["inventory"],
     "expected_root_cause_category": None,
     "ground_truth": "Yes — views stayed high for Smart Watch X while purchases dropped to zero due to stock-out."},

    {"id": "inventory_03", "category": "inventory_supply", "question": "Which products are close to stock-out?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic", "expected_agents_subset": ["inventory"],
     "expected_root_cause_category": None, "ground_truth": "Smart Watch X was at low/zero stock around yesterday."},

    {"id": "marketing_01", "category": "marketing_campaign", "question": "Were any campaigns paused or underperforming?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic", "expected_agents_subset": ["marketing"],
     "expected_root_cause_category": None, "ground_truth": "No campaigns were paused or significantly underperforming yesterday."},

    {"id": "marketing_02", "category": "marketing_campaign", "question": "Which channel performed the worst yesterday?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic", "expected_agents_subset": ["marketing"],
     "expected_root_cause_category": None, "ground_truth": "Channel performance was largely normal; no significant channel anomaly."},

    {"id": "support_01", "category": "customer_support", "question": "Did customer complaints increase yesterday?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic", "expected_agents_subset": ["support"],
     "expected_root_cause_category": None, "ground_truth": "Yes — a spike in delivery-delay complaints occurred yesterday."},

    {"id": "support_02", "category": "customer_support", "question": "Are refunds or returns higher than usual?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic", "expected_agents_subset": ["support"],
     "expected_root_cause_category": None, "ground_truth": "Refund rate yesterday was close to the typical baseline."},

    {"id": "cross_01", "category": "cross_domain", "question": "Was the sales drop caused by inventory, marketing, or customer issues?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic",
     "expected_agents_subset": ["sales", "inventory", "marketing", "support"],
     "expected_root_cause_category": ["inventory", "mixed"],
     "ground_truth": "Primarily an inventory issue (Smart Watch X stock-out) with a secondary support signal "
                      "(delivery-delay complaints); marketing was not a factor."},

    {"id": "cross_02", "category": "cross_domain", "question": "Did out-of-stock items also have active campaigns?",
     "target_date": YESTERDAY, "expected_intent": "diagnostic", "expected_agents_subset": ["inventory", "marketing"],
     "expected_root_cause_category": None,
     "ground_truth": "Smart Watch X was out of stock; it was not the target of any paused or anomalous campaign."},

    {"id": "memory_01", "category": "memory", "question": "Has this happened before?",
     "target_date": YESTERDAY, "expected_intent": "memory", "expected_agents_subset": ["memory"],
     "expected_root_cause_category": None, "expected_most_similar_incident": "INC-A",
     "ground_truth": "Yes — a similar inventory stock-out incident (INC-A, Wireless Earbuds Pro) occurred previously."},

    {"id": "memory_02", "category": "memory", "question": "What did we do last time sales dropped like this?",
     "target_date": YESTERDAY, "expected_intent": "memory", "expected_agents_subset": ["memory"],
     "expected_root_cause_category": None, "expected_most_similar_incident": "INC-A",
     "ground_truth": "Last time (INC-A), the team paused the related campaign and restocked the product, "
                      "recovering sales within a day."},

    {"id": "memory_03", "category": "memory", "question": "Did discounts help previously?",
     "target_date": YESTERDAY, "expected_intent": "memory", "expected_agents_subset": ["memory"],
     "expected_root_cause_category": None, "expected_most_similar_incident": "INC-B",
     "ground_truth": "Yes — in a past marketing-driven drop (INC-B), a 10% discount plus resuming the paused "
                      "campaign recovered most lost sales within 2 days."},

    {"id": "memory_04", "category": "memory", "question": "Which actions worked best in past incidents?",
     "target_date": YESTERDAY, "expected_intent": "memory", "expected_agents_subset": ["memory"],
     "expected_root_cause_category": None,
     "ground_truth": "Restocking plus pausing the related campaign (INC-A) recovered sales fastest, within 1 day."},

    {"id": "action_01", "category": "action_oriented", "question": "Fix the problem.",
     "target_date": YESTERDAY, "expected_intent": "action", "expected_agents_subset": [],
     "expected_root_cause_category": None, "requires_prior_turn": True,
     "ground_truth": "Propose restocking Smart Watch X and/or escalating the delivery-delay complaints."},

    {"id": "action_02", "category": "action_oriented", "question": "Restock affected products.",
     "target_date": YESTERDAY, "expected_intent": "action", "expected_agents_subset": [],
     "expected_root_cause_category": None, "requires_prior_turn": True,
     "ground_truth": "Restock Smart Watch X (ELEC-002)."},

    {"id": "report_01", "category": "reporting", "question": "Summarize yesterday's business health.",
     "target_date": YESTERDAY, "expected_intent": "report",
     "expected_agents_subset": ["sales", "inventory", "marketing", "support"], "expected_root_cause_category": None,
     "ground_truth": "Business health was mildly impacted by an inventory stock-out and a complaint uptick; "
                      "marketing was unaffected."},

    {"id": "report_02", "category": "reporting", "question": "Create an executive summary of the issue.",
     "target_date": YESTERDAY, "expected_intent": "report",
     "expected_agents_subset": ["sales", "inventory", "marketing", "support"], "expected_root_cause_category": None,
     "ground_truth": "An inventory stock-out on a key product, compounded by a delivery-delay complaint spike, "
                      "reduced yesterday's sales."},
]