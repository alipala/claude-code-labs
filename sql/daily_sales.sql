-- The daily sales summary: one row per order date and category.
-- The business rules behind these columns are in docs/mapping.md.
SELECT
    order_date,
    category,
    ROUND(COALESCE(SUM(amount), 0), 2)  AS revenue,
    COUNT(*)                            AS order_count,
    ROUND(SUM(amount) / COUNT(*), 2)    AS avg_order_value
FROM orders
GROUP BY order_date, category
ORDER BY order_date, category;
