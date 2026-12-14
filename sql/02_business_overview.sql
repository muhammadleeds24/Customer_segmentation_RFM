-- 02_business_overview.sql
-- Exploratory business questions. Each query starts with a "-- name:" line so
-- the notebook can run them one by one.

-- name: data_quality
SELECT
    COUNT(*)                                             AS raw_rows,
    SUM(CustomerID IS NULL)                              AS rows_without_customer,
    SUM(Invoice LIKE 'C%')                               AS cancellation_rows,
    (SELECT COUNT(*) FROM transactions_clean)            AS clean_rows,
    (SELECT COUNT(DISTINCT CustomerID) FROM transactions_clean) AS customers,
    (SELECT COUNT(DISTINCT Invoice) FROM transactions_clean)    AS orders,
    (SELECT ROUND(SUM(Revenue), 0) FROM transactions_clean)     AS revenue
FROM transactions_raw;

-- name: monthly_revenue
SELECT
    strftime('%Y-%m', InvoiceDate)  AS month,
    ROUND(SUM(Revenue), 0)          AS revenue,
    COUNT(DISTINCT Invoice)         AS orders,
    COUNT(DISTINCT CustomerID)      AS active_customers
FROM transactions_clean
GROUP BY month
ORDER BY month;

-- name: revenue_by_country
SELECT
    Country,
    COUNT(DISTINCT CustomerID)                       AS customers,
    ROUND(SUM(Revenue), 0)                           AS revenue,
    ROUND(100.0 * SUM(Revenue) / (SELECT SUM(Revenue) FROM transactions_clean), 1) AS revenue_share_pct
FROM transactions_clean
GROUP BY Country
ORDER BY revenue DESC
LIMIT 10;

-- name: top_products
SELECT
    StockCode,
    MAX(Description)                AS description,
    SUM(Quantity)                   AS units,
    ROUND(SUM(Revenue), 0)          AS revenue,
    COUNT(DISTINCT CustomerID)      AS customers
FROM transactions_clean
GROUP BY StockCode
ORDER BY revenue DESC
LIMIT 10;

-- name: order_value
SELECT
    ROUND(AVG(order_value), 2)      AS avg_order_value,
    ROUND(AVG(items), 1)            AS avg_lines_per_order
FROM (
    SELECT Invoice, SUM(Revenue) AS order_value, COUNT(*) AS items
    FROM transactions_clean
    GROUP BY Invoice
);

-- name: repeat_customers
SELECT
    COUNT(*)                                            AS customers,
    SUM(orders = 1)                                     AS one_time_buyers,
    SUM(orders > 1)                                     AS repeat_buyers,
    ROUND(100.0 * SUM(orders > 1) / COUNT(*), 1)        AS repeat_rate_pct
FROM (
    SELECT CustomerID, COUNT(DISTINCT Invoice) AS orders
    FROM transactions_clean
    GROUP BY CustomerID
);

-- name: revenue_concentration
-- Share of revenue from the top 20% of customers (the "80/20" check)
WITH customer_revenue AS (
    SELECT CustomerID, SUM(Revenue) AS revenue,
           NTILE(5) OVER (ORDER BY SUM(Revenue) DESC) AS quintile
    FROM transactions_clean
    GROUP BY CustomerID
)
SELECT
    quintile,
    COUNT(*)                                                         AS customers,
    ROUND(SUM(revenue), 0)                                           AS revenue,
    ROUND(100.0 * SUM(revenue) / (SELECT SUM(revenue) FROM customer_revenue), 1) AS revenue_share_pct
FROM customer_revenue
GROUP BY quintile
ORDER BY quintile;

-- name: cancellation_rate
SELECT
    ROUND(100.0 * COUNT(DISTINCT CASE WHEN Invoice LIKE 'C%' THEN Invoice END)
          / COUNT(DISTINCT Invoice), 1)                 AS cancelled_invoice_pct
FROM transactions_raw
WHERE CustomerID IS NOT NULL;
