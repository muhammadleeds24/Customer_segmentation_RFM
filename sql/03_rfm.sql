-- 03_rfm.sql
-- Recency, Frequency, Monetary value per customer, 1-5 scores and named segments.
-- Snapshot date = the day after the last invoice in the data (2011-12-10).

DROP TABLE IF EXISTS rfm;

CREATE TABLE rfm AS
WITH snapshot AS (
    SELECT DATE(MAX(InvoiceDate), '+1 day') AS snapshot_date
    FROM transactions_clean
),
base AS (
    SELECT
        c.CustomerID,
        MAX(c.Country)                                                       AS Country,
        CAST(julianday(s.snapshot_date) - julianday(DATE(MAX(c.InvoiceDate))) AS INTEGER) AS recency_days,
        COUNT(DISTINCT c.Invoice)                                            AS frequency,
        ROUND(SUM(c.Revenue), 2)                                             AS monetary,
        DATE(MIN(c.InvoiceDate))                                             AS first_purchase,
        DATE(MAX(c.InvoiceDate))                                             AS last_purchase
    FROM transactions_clean c
    CROSS JOIN snapshot s
    GROUP BY c.CustomerID
),
scored AS (
    -- Recency and Monetary: quintiles via CUME_DIST, which gives tied values the same
    -- score (NTILE would split ties arbitrarily). Fewer days since last order = better,
    -- so recency is ranked descending.
    SELECT
        *,
        MIN(5, CAST(CUME_DIST() OVER (ORDER BY recency_days DESC) * 5 + 0.9999 AS INTEGER)) AS r_score,
        -- Frequency: 28% of customers ordered once, so percentiles can't separate them.
        -- Use business-friendly order bands instead.
        CASE WHEN frequency >= 10 THEN 5 WHEN frequency >= 5 THEN 4
             WHEN frequency >= 3 THEN 3 WHEN frequency = 2 THEN 2 ELSE 1 END                   AS f_score,
        MIN(5, CAST(CUME_DIST() OVER (ORDER BY monetary)          * 5 + 0.9999 AS INTEGER)) AS m_score
    FROM base
)
SELECT
    *,
    r_score || f_score || m_score AS rfm_code,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
        WHEN r_score >= 4 AND f_score <= 1 THEN 'New'
        WHEN r_score >= 4                  THEN 'Potential loyalists'
        WHEN r_score  = 3                  THEN 'Need attention'
        WHEN f_score >= 3                  THEN 'At risk'
        ELSE                                    'Hibernating'
    END AS segment
FROM scored;

CREATE INDEX ix_rfm_customer ON rfm (CustomerID);

-- Segment summary (also used by the dashboard)
DROP VIEW IF EXISTS rfm_segment_summary;
CREATE VIEW rfm_segment_summary AS
SELECT
    segment,
    COUNT(*)                                                    AS customers,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM rfm), 1)     AS customer_share_pct,
    ROUND(SUM(monetary), 0)                                     AS revenue,
    ROUND(100.0 * SUM(monetary) / (SELECT SUM(monetary) FROM rfm), 1) AS revenue_share_pct,
    ROUND(AVG(recency_days), 0)                                 AS avg_recency_days,
    ROUND(AVG(frequency), 1)                                    AS avg_orders,
    ROUND(AVG(monetary), 0)                                     AS avg_spend
FROM rfm
GROUP BY segment;
