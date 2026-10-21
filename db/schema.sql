CREATE TABLE IF NOT EXISTS products (
    product_id      SERIAL PRIMARY KEY,
    sku              VARCHAR(20) UNIQUE NOT NULL,
    name             VARCHAR(100) NOT NULL,
    category         VARCHAR(50) NOT NULL,
    price            NUMERIC(10,2) NOT NULL,
    cost             NUMERIC(10,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS campaigns (
    campaign_id      SERIAL PRIMARY KEY,
    name             VARCHAR(100) UNIQUE NOT NULL,
    channel          VARCHAR(50) NOT NULL,
    status           VARCHAR(20) NOT NULL DEFAULT 'active',
    daily_budget     NUMERIC(10,2) NOT NULL,
    start_date       DATE NOT NULL,
    end_date         DATE
);

CREATE TABLE IF NOT EXISTS campaign_products (
    campaign_id      INT REFERENCES campaigns(campaign_id),
    product_id       INT REFERENCES products(product_id),
    PRIMARY KEY (campaign_id, product_id)
);

CREATE TABLE IF NOT EXISTS campaign_metrics (
    metric_id        SERIAL PRIMARY KEY,
    campaign_id      INT REFERENCES campaigns(campaign_id),
    date             DATE NOT NULL,
    impressions      INT NOT NULL DEFAULT 0,
    clicks           INT NOT NULL DEFAULT 0,
    spend            NUMERIC(10,2) NOT NULL DEFAULT 0,
    conversions      INT NOT NULL DEFAULT 0,
    UNIQUE (campaign_id, date)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id         SERIAL PRIMARY KEY,
    order_date       DATE NOT NULL,
    customer_id      VARCHAR(20) NOT NULL,
    region           VARCHAR(20) NOT NULL,
    total_amount     NUMERIC(10,2) NOT NULL,
    status           VARCHAR(20) NOT NULL DEFAULT 'completed'
);

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id    SERIAL PRIMARY KEY,
    order_id         INT REFERENCES orders(order_id),
    product_id       INT REFERENCES products(product_id),
    quantity         INT NOT NULL,
    unit_price       NUMERIC(10,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS inventory_snapshots (
    snapshot_id      SERIAL PRIMARY KEY,
    product_id       INT REFERENCES products(product_id),
    date             DATE NOT NULL,
    stock_qty        INT NOT NULL,
    status           VARCHAR(20) NOT NULL DEFAULT 'in_stock',
    UNIQUE (product_id, date)
);

CREATE TABLE IF NOT EXISTS product_views (
    view_id          SERIAL PRIMARY KEY,
    product_id       INT REFERENCES products(product_id),
    date             DATE NOT NULL,
    views            INT NOT NULL DEFAULT 0,
    add_to_cart      INT NOT NULL DEFAULT 0,
    purchases        INT NOT NULL DEFAULT 0,
    UNIQUE (product_id, date)
);

CREATE TABLE IF NOT EXISTS complaints (
    complaint_id     SERIAL PRIMARY KEY,
    date             DATE NOT NULL,
    customer_id      VARCHAR(20) NOT NULL,
    product_id       INT REFERENCES products(product_id),
    category         VARCHAR(50) NOT NULL,
    description      TEXT,
    sentiment        VARCHAR(10) DEFAULT 'negative'
);

CREATE TABLE IF NOT EXISTS refunds (
    refund_id        SERIAL PRIMARY KEY,
    order_id         INT REFERENCES orders(order_id),
    date             DATE NOT NULL,
    reason           VARCHAR(50),
    amount           NUMERIC(10,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id          VARCHAR(20) PRIMARY KEY,
    title                VARCHAR(150) NOT NULL,
    start_date           DATE NOT NULL,
    end_date             DATE,
    root_cause_category  VARCHAR(30),
    description          TEXT,
    status               VARCHAR(20) NOT NULL DEFAULT 'open'
);

CREATE TABLE IF NOT EXISTS actions_log (
    action_id        SERIAL PRIMARY KEY,
    incident_id       VARCHAR(20) REFERENCES incidents(incident_id),
    action_type       VARCHAR(50) NOT NULL,
    params            JSONB NOT NULL,
    proposed_by       VARCHAR(50),
    approved          BOOLEAN,
    approved_by       VARCHAR(50) DEFAULT 'human_ops',
    before_state      JSONB,
    after_state       JSONB,
    executed_at       TIMESTAMP
);

CREATE TABLE IF NOT EXISTS incident_outcomes (
    outcome_id           SERIAL PRIMARY KEY,
    incident_id          VARCHAR(20) REFERENCES incidents(incident_id),
    outcome_description  TEXT,
    metric_recovered     BOOLEAN,
    recovery_days        INT,
    recorded_at          TIMESTAMP DEFAULT now()
);

CREATE TABLE IF NOT EXISTS support_tickets (
    ticket_id            SERIAL PRIMARY KEY,
    created_at           TIMESTAMP DEFAULT now(),
    customer_id          VARCHAR(20),
    subject              VARCHAR(150),
    description          TEXT,
    status               VARCHAR(20) DEFAULT 'open',
    related_incident_id  VARCHAR(20) REFERENCES incidents(incident_id)
);

CREATE TABLE IF NOT EXISTS promotions (
    promotion_id          SERIAL PRIMARY KEY,
    product_ids           INT[] NOT NULL,
    discount_pct          NUMERIC(5,2) NOT NULL,
    start_date            DATE NOT NULL,
    end_date              DATE,
    created_by_action_id  INT REFERENCES actions_log(action_id)
);

CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_order_items_product ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_inventory_product_date ON inventory_snapshots(product_id, date);
CREATE INDEX IF NOT EXISTS idx_campaign_metrics_date ON campaign_metrics(campaign_id, date);
CREATE INDEX IF NOT EXISTS idx_complaints_date ON complaints(date);
CREATE INDEX IF NOT EXISTS idx_product_views_date ON product_views(product_id, date);