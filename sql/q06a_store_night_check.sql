-- Q6 prep: every night-enabled store x every night since launch, and how many have orders.
WITH nights AS (
    SELECT CAST(d AS DATE) AS night_date
    FROM generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS t(d)
),
store_nights AS (
    SELECT s.store_id, s.city, n.night_date
    FROM read_csv_auto('data/stores.csv') AS s
    CROSS JOIN nights AS n
    WHERE s.night_enabled
),
night_orders AS (
    SELECT store_id, CAST(created_ist AS DATE) AS night_date, COUNT(*) AS orders
    FROM orders
    WHERE since_launch AND is_night
    GROUP BY store_id, night_date
)
SELECT COUNT(*) AS store_nights,
       COUNT(no.orders) AS store_nights_with_orders,
       COUNT(*) - COUNT(no.orders) AS empty_store_nights,
       COUNT(*) * (SELECT night_store_cost_per_store_per_night_inr FROM cost) AS total_night_store_cost
FROM store_nights AS sn
LEFT JOIN night_orders AS no
       ON no.store_id = sn.store_id AND no.night_date = sn.night_date;