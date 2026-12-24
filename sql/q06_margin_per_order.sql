-- Q6: contribution margin per order for night and day since launch.
-- margin = net revenue - rider cost - packaging - night store cost (night only).
-- The night store cost is 16 stores x 56 nights x the cost per store-night, spread over all night orders.
WITH store_cost AS (
    SELECT
        COUNT(*) *
        (DATE_DIFF('day', DATE '2026-09-28', DATE '2026-11-22') + 1) *
        (SELECT night_store_cost_per_store_per_night_inr FROM cost)
        AS total_store_cost
    FROM read_csv_auto('data/stores.csv')
    WHERE night_enabled
)
SELECT
    period,
    COUNT(*) AS total_orders,
    ROUND(AVG(variable_margin), 2) AS avg_variable_margin,
    ROUND(
        CASE
            WHEN period = 'Night'
            THEN (SELECT total_store_cost FROM store_cost) / COUNT(*)
            ELSE 0
        END, 2
    ) AS store_cost_per_order,
    ROUND(
        (
            SUM(variable_margin) -
            CASE
                WHEN period = 'Night'
                THEN (SELECT total_store_cost FROM store_cost)
                ELSE 0
            END
        ) / COUNT(*), 2
    ) AS margin_per_order
FROM pm
GROUP BY period
ORDER BY period;