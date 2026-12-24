-- Q12d: night variable margin per assigned user, by experiment group.
WITH night AS (
    SELECT customer_id,
           COUNT(*) AS orders,
           SUM(variable_margin) AS margin
    FROM pm
    WHERE period = 'Night'
    GROUP BY customer_id
)
SELECT
    a.experiment_group,
    COUNT(*) AS assigned_users,
    SUM(COALESCE(n.orders, 0)) AS night_orders,
    ROUND(SUM(COALESCE(n.margin, 0)), 0) AS night_variable_margin,
    ROUND(SUM(COALESCE(n.margin, 0)) / COUNT(*), 2) AS margin_per_assigned_user,
    ROUND(SUM(COALESCE(n.margin, 0)) / SUM(COALESCE(n.orders, 0)), 2) AS margin_per_order
FROM read_csv_auto('data/experiment_assignment.csv') AS a
LEFT JOIN night AS n ON n.customer_id = a.customer_id
GROUP BY a.experiment_group
ORDER BY a.experiment_group;