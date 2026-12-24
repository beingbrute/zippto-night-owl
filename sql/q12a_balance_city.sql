-- Q12a: city mix of each experiment group (balance check).
SELECT
    a.experiment_group,
    c.city AS city,
    COUNT(*) AS users,
    ROUND(
        100.0 * COUNT(*) /
        SUM(COUNT(*)) OVER (PARTITION BY a.experiment_group), 2
    ) AS share_pct
FROM read_csv_auto('data/experiment_assignment.csv') AS a
JOIN read_csv_auto('data/customers.csv') AS c
    ON c.customer_id = a.customer_id
GROUP BY a.experiment_group, c.city
ORDER BY c.city, a.experiment_group;