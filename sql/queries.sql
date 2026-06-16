-- Multi-Channel Marketing Analytics SQL Queries
-- This script contains queries to calculate key marketing metrics, analyze customer journeys, and run performance analytics.

-- ====================================================================
-- 1. Campaign Performance and Efficiency Overview
-- Calculates Impressions, Clicks, Spend, CTR, CPC, and baseline ROAS/CAC
-- Note: Heuristic Last-Touch attribution is used here as a standard SQL baseline.
-- ====================================================================
-- SELECT 
--     c.channel,
--     c.campaign_name,
--     c.spend,
--     c.impressions,
--     c.clicks,
--     ROUND(CAST(c.clicks AS REAL) / c.impressions * 100, 3) AS ctr_percentage,
--     CASE WHEN c.clicks > 0 THEN ROUND(c.spend / c.clicks, 2) ELSE 0 END AS cpc,
--     COUNT(DISTINCT CASE WHEN t.event_type = 'conversion' THEN t.customer_id END) AS conversions,
--     ROUND(SUM(t.revenue), 2) AS last_touch_revenue,
--     CASE WHEN c.spend > 0 THEN ROUND(SUM(t.revenue) / c.spend, 2) ELSE 0 END AS roas,
--     CASE WHEN COUNT(DISTINCT CASE WHEN t.event_type = 'conversion' THEN t.customer_id END) > 0 
--          THEN ROUND(c.spend / COUNT(DISTINCT CASE WHEN t.event_type = 'conversion' THEN t.customer_id END), 2)
--          ELSE 0 END AS cac
-- FROM campaigns c
-- LEFT JOIN touchpoints t ON c.campaign_id = t.campaign_id AND t.event_type = 'conversion'
-- GROUP BY c.campaign_id
-- ORDER BY spend DESC;


-- ====================================================================
-- 2. Channel-Level Summary (Impressions, Clicks, Spend, CTR, CPC)
-- Summarizes overall marketing spend efficiency by acquisition channel.
-- ====================================================================
-- Query: Channel Summary
SELECT 
    channel,
    SUM(spend) AS total_spend,
    SUM(impressions) AS total_impressions,
    SUM(clicks) AS total_clicks,
    ROUND(CAST(SUM(clicks) AS REAL) / SUM(impressions) * 100, 3) AS overall_ctr_pct,
    CASE WHEN SUM(clicks) > 0 THEN ROUND(SUM(spend) / SUM(clicks), 2) ELSE 0 END AS overall_cpc
FROM campaigns
GROUP BY channel
ORDER BY total_spend DESC;


-- ====================================================================
-- 3. Customer Acquisition Cost (CAC) and Lifetime Value (LTV) by Cohort
-- Measures cohort-level metrics and LTV to Last-Touch CAC ratios
-- ====================================================================
-- Query: Cohort LTV & CAC
SELECT 
    cohort,
    COUNT(customer_id) AS new_customers,
    ROUND(AVG(ltv), 2) AS avg_customer_ltv,
    ROUND(SUM(ltv), 2) AS total_cohort_value
FROM customers
GROUP BY cohort
ORDER BY cohort;


-- ====================================================================
-- 4. Customer Journey Analysis: Path Length Distribution
-- Analyzes how many touchpoints a customer interacts with before converting.
-- ====================================================================
-- Query: Journey Path Lengths
WITH journey_lengths AS (
    SELECT 
        cookie_id,
        COUNT(touchpoint_id) AS path_length
    FROM touchpoints
    WHERE event_type != 'conversion' -- Count only marketing clicks/visits
    GROUP BY cookie_id
)
SELECT 
    path_length,
    COUNT(cookie_id) AS total_journeys,
    ROUND(CAST(COUNT(cookie_id) AS REAL) / (SELECT COUNT(DISTINCT cookie_id) FROM touchpoints) * 100, 2) AS percentage_of_journeys
FROM journey_lengths
GROUP BY path_length
ORDER BY path_length;


-- ====================================================================
-- 5. Top 10 High-Impact Conversion Paths
-- Identifies the most common sequences of touchpoints that lead to conversion.
-- ====================================================================
-- Query: Top Conversion Paths
WITH ordered_touchpoints AS (
    SELECT 
        cookie_id,
        channel,
        timestamp,
        ROW_NUMBER() OVER(PARTITION BY cookie_id ORDER BY timestamp) as row_num
    FROM touchpoints
    WHERE event_type != 'conversion'
),
path_strings AS (
    SELECT 
        cookie_id,
        -- SQLite standard string concatenation for paths
        GROUP_CONCAT(channel, ' -> ') AS path_flow
    FROM ordered_touchpoints
    GROUP BY cookie_id
)
SELECT 
    p.path_flow,
    COUNT(DISTINCT t.customer_id) AS conversions,
    ROUND(SUM(t.revenue), 2) AS total_revenue,
    ROUND(AVG(t.revenue), 2) AS avg_order_value
FROM path_strings p
JOIN touchpoints t ON p.cookie_id = t.cookie_id
WHERE t.event_type = 'conversion'
GROUP BY p.path_flow
ORDER BY conversions DESC
LIMIT 10;


-- ====================================================================
-- 6. Customer Segment Value Analysis
-- Breaks down revenue and LTV by Customer Segment
-- ====================================================================
-- Query: Segment Value Analysis
SELECT 
    customer_segment,
    COUNT(customer_id) AS customer_count,
    ROUND(AVG(ltv), 2) AS average_ltv,
    ROUND(SUM(ltv), 2) AS total_ltv_contribution,
    ROUND(CAST(COUNT(customer_id) AS REAL) / (SELECT COUNT(*) FROM customers) * 100, 2) AS customer_pct
FROM customers
GROUP BY customer_segment
ORDER BY average_ltv DESC;


-- ====================================================================
-- 7. Campaign Performance Matrix (Last Touch Baseline)
-- Highlights the most efficient and least efficient marketing campaigns
-- ====================================================================
-- Query: Campaign Performance Matrix
SELECT 
    c.campaign_name,
    c.channel,
    c.spend,
    c.clicks,
    COUNT(DISTINCT t.customer_id) AS last_touch_conversions,
    ROUND(SUM(t.revenue), 2) AS last_touch_revenue,
    CASE WHEN c.spend > 0 THEN ROUND(SUM(t.revenue) / c.spend, 2) ELSE 0 END AS last_touch_roas,
    CASE WHEN COUNT(DISTINCT t.customer_id) > 0 THEN ROUND(c.spend / COUNT(DISTINCT t.customer_id), 2) ELSE 0 END AS last_touch_cac
FROM campaigns c
LEFT JOIN touchpoints t ON c.campaign_id = t.campaign_id AND t.event_type = 'conversion'
WHERE c.spend > 0
GROUP BY c.campaign_id
ORDER BY last_touch_roas DESC;
