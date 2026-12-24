-- Q12c: signup-date balance of each experiment group.
SELECT
    a.experiment_group,
    COUNT(*) AS users,
    MIN(CAST(c.signup_date AS DATE)) AS earliest_signup,
    MAX(CAST(c.signup_date AS DATE)) AS latest_signup,
    ROUND(
        AVG(DATE_DIFF('day', CAST(c.signup_date AS DATE),
        DATE '2026-09-28')), 2
    ) AS avg_days_since_signup_at_launch
FROM read_csv_auto('data/experiment_assignment.csv') AS a
JOIN read_csv_auto('data/customers.csv') AS c
    ON c.customer_id = a.customer_id
GROUP BY a.experiment_group
ORDER BY a.experiment_group;