-- Q12: night orders per assigned user since launch, by experiment group.
WITH night_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM p
    WHERE period = 'Night'
    GROUP BY customer_id
),
rates AS (
    SELECT
        a.experiment_group,
        COUNT(*) AS assigned_users,
        SUM(COALESCE(n.night_orders, 0)) AS night_orders,
        ROUND(SUM(COALESCE(n.night_orders, 0)) * 1.0 / COUNT(*), 6) AS night_orders_per_user
    FROM read_csv_auto('data/experiment_assignment.csv') AS a
    LEFT JOIN night_orders AS n ON n.customer_id = a.customer_id
    GROUP BY a.experiment_group
)
SELECT
    MAX(night_orders_per_user) FILTER (WHERE experiment_group = 'control') AS control_rate,
    MAX(night_orders_per_user) FILTER (WHERE experiment_group = 'free_delivery') AS free_rate,
    ROUND((free_rate / control_rate - 1) * 100, 3) AS lift_pct
FROM rates;