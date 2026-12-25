-- Q13a: daytime orders per customer BEFORE launch, for the same night buyers vs everyone else.
WITH night_buyers AS (
    SELECT DISTINCT customer_id
    FROM p
    WHERE period = 'Night'
),
day_orders AS (
    SELECT customer_id, COUNT(*) AS day_orders
    FROM orders
    WHERE since_launch = FALSE
    GROUP BY customer_id
)
SELECT
    CASE
        WHEN nb.customer_id IS NOT NULL THEN 'night buyer'
        ELSE 'other customer'
    END AS customer_type,
    COUNT(*) AS customers,
    ROUND(AVG(COALESCE(d.day_orders, 0)), 4) AS day_orders_per_customer
FROM read_csv_auto('data/customers.csv') AS c
LEFT JOIN night_buyers AS nb ON nb.customer_id = c.customer_id
LEFT JOIN day_orders AS d ON d.customer_id = c.customer_id
GROUP BY customer_type
ORDER BY customer_type;