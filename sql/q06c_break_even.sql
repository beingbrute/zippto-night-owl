-- Break-even: night orders needed per store-night to cover the store cost, by pricing group.
-- break-even orders = cost per store-night / average variable margin per night order.
-- control pays the night fee; free_delivery does not; 'all' is the actual mix.
SELECT
    COALESCE(a.experiment_group, 'all') AS experiment_group,
    COUNT(*) AS night_orders,
    ROUND(AVG(p.variable_margin), 2) AS avg_variable_margin,
    ROUND(
        (SELECT night_store_cost_per_store_per_night_inr FROM cost)
        / NULLIF(AVG(p.variable_margin), 0), 1
    ) AS break_even_orders
FROM pm AS p
JOIN read_csv_auto('data/experiment_assignment.csv') AS a
    ON p.customer_id = a.customer_id
WHERE p.period = 'Night'
GROUP BY GROUPING SETS (
    (a.experiment_group),
    ()
)
ORDER BY experiment_group;