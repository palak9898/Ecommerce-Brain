-- 1. Daily revenue/order trend for the live week — should dip on the last day
SELECT order_date, COUNT(*) AS order_count, SUM(total_amount) AS revenue, ROUND(AVG(total_amount),2) AS aov
FROM orders WHERE order_date >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY order_date ORDER BY order_date;

-- 2. Smart Watch X stock status across the live week
SELECT s.date, s.stock_qty, s.status FROM inventory_snapshots s
JOIN products p ON p.product_id = s.product_id
WHERE p.sku = 'ELEC-002' AND s.date >= CURRENT_DATE - INTERVAL '7 days'
ORDER BY s.date;

-- 3. Complaint spike check for the live week
SELECT date, category, COUNT(*) FROM complaints
WHERE date >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY date, category ORDER BY date;

-- 4. Confirm all 3 historical incidents + actions/outcomes exist
SELECT i.incident_id, i.root_cause_category, i.status, a.action_type, o.metric_recovered, o.recovery_days
FROM incidents i
LEFT JOIN actions_log a ON a.incident_id = i.incident_id
LEFT JOIN incident_outcomes o ON o.incident_id = i.incident_id
ORDER BY i.incident_id;

-- 5. Confirm live incident is still 'open' with zero actions logged
SELECT * FROM incidents WHERE incident_id = 'INC-LIVE';
SELECT * FROM actions_log WHERE incident_id = 'INC-LIVE';  -- expect 0 rows