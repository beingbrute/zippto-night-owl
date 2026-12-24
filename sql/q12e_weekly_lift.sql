-- Q12e: night orders per 1,000 assigned users, by week since launch.
WITH users AS (
    SELECT experiment_group, COUNT(*) AS n
    FROM read_csv_auto('data/experiment_assignment.csv')
    GROUP BY experiment_group
),
weekly AS (
    SELECT a.experiment_group,
           o.week - 8 AS launch_week,
           COUNT(*) AS night_orders
    FROM orders AS o
    JOIN read_csv_auto('data/experiment_assignment.csv') AS a
        ON a.customer_id = o.customer_id
    WHERE o.is_night AND o.since_launch
    GROUP BY a.experiment_group, o.week - 8
)
SELECT
    w.launch_week,
    ROUND(1000.0 * MAX(w.night_orders * 1.0 / u.n)
        FILTER (WHERE w.experiment_group = 'control'), 2) AS control_per_1000,
    ROUND(1000.0 * MAX(w.night_orders * 1.0 / u.n)
        FILTER (WHERE w.experiment_group = 'free_delivery'), 2) AS free_per_1000,
    ROUND(free_per_1000 - control_per_1000, 2) AS extra_per_1000
FROM weekly AS w
JOIN users AS u ON u.experiment_group = w.experiment_group
GROUP BY w.launch_week
ORDER BY w.launch_week;