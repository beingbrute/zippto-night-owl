-- Q12b: orders per assigned user BEFORE launch, by experiment group (balance check).
WITH pre AS (
    SELECT customer_id, COUNT(*) AS pre_orders
    FROM orders
    WHERE since_launch = FALSE
    GROUP BY customer_id
)
SELECT
    a.experiment_group,
    COUNT(*) AS assigned_users,
    SUM(COALESCE(pre.pre_orders, 0)) AS pre_orders,
    ROUND(
        SUM(COALESCE(pre.pre_orders, 0)) * 1.0 / COUNT(*), 4
    ) AS pre_orders_per_user
FROM read_csv_auto('data/experiment_assignment.csv') AS a
LEFT JOIN pre ON pre.customer_id = a.customer_id
GROUP BY a.experiment_group
ORDER BY a.experiment_group;