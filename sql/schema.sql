-- Schema for Multi-Channel Marketing Analytics & Attribution Framework

-- Table: campaigns
-- Stores marketing spend, impressions, clicks at the campaign and channel level
CREATE TABLE IF NOT EXISTS campaigns (
    campaign_id INTEGER PRIMARY KEY,
    campaign_name TEXT NOT NULL,
    channel TEXT NOT NULL,
    spend REAL NOT NULL,
    impressions INTEGER NOT NULL,
    clicks INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL
);

-- Table: customers
-- Stores profiles of converted customers, their lifetime value, and cohort info
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY,
    signup_date TEXT NOT NULL,
    cohort TEXT NOT NULL,
    customer_segment TEXT NOT NULL,
    first_touch_channel TEXT NOT NULL,
    ltv REAL NOT NULL
);

-- Table: touchpoints
-- Stores every session or interaction a visitor has with the brand
CREATE TABLE IF NOT EXISTS touchpoints (
    touchpoint_id INTEGER PRIMARY KEY AUTOINCREMENT,
    cookie_id TEXT NOT NULL,
    customer_id INTEGER,
    timestamp TEXT NOT NULL,
    channel TEXT NOT NULL,
    campaign_id INTEGER,
    event_type TEXT NOT NULL, -- 'impression', 'click', 'visit', 'conversion'
    revenue REAL DEFAULT 0,
    FOREIGN KEY(campaign_id) REFERENCES campaigns(campaign_id),
    FOREIGN KEY(customer_id) REFERENCES customers(customer_id)
);

-- Indexing for performance
CREATE INDEX IF NOT EXISTS idx_touchpoints_cookie ON touchpoints(cookie_id);
CREATE INDEX IF NOT EXISTS idx_touchpoints_customer ON touchpoints(customer_id);
CREATE INDEX IF NOT EXISTS idx_touchpoints_channel ON touchpoints(channel);
CREATE INDEX IF NOT EXISTS idx_touchpoints_campaign ON touchpoints(campaign_id);
