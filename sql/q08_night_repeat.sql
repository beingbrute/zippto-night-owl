-- Q8: of customers with at least one night order since launch, % with 2 or more.
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (WHERE night_orders >= 2) AS repeat_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE night_orders >= 2)
        / COUNT(*), 4
    ) AS night_repeat_rate_pct
FROM (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM p
    WHERE period = 'Night'
    GROUP BY customer_id
) AS customer_orders;