-- Q7: contribution margin per night order by city, most negative first (the first row is the answer).
-- Each city's store cost = its night-enabled stores x 56 nights x cost per store-night, spread over its night orders.
WITH city_cost AS (
    SELECT
        city,
        COUNT(*) *
        (DATE_DIFF('day', DATE '2026-09-28', DATE '2026-11-22') + 1) *
        (SELECT night_store_cost_per_store_per_night_inr FROM cost)
        AS total_store_cost
    FROM read_csv_auto('data/stores.csv')
    WHERE night_enabled
    GROUP BY city
)
SELECT
    p.city,
    COUNT(*) AS night_orders,
    ROUND(
        (SUM(p.variable_margin) - c.total_store_cost)
        / COUNT(*), 2
    ) AS margin_per_order
FROM pm AS p
JOIN city_cost AS c ON p.city = c.city
WHERE p.period = 'Night'
GROUP BY p.city, c.total_store_cost
ORDER BY margin_per_order ASC;