-- Scenario (modelled, NOT measured): if the night fee were restored for everyone,
-- assume every customer orders at night like the control group, with the control group's margin per order.
-- Store costs are assumed unchanged. Compared with what actually happened, by city.
WITH cust AS (
    SELECT c.customer_id, c.city, a.experiment_group
    FROM read_csv_auto('data/customers.csv') AS c
    JOIN read_csv_auto('data/experiment_assignment.csv') AS a USING (customer_id)
),
users_city AS (
    SELECT city,
           COUNT(*) AS users,
           COUNT(*) FILTER (WHERE experiment_group = 'control') AS control_users
    FROM cust
    GROUP BY city
),
night_city AS (
    SELECT p.city,
           COUNT(*) AS orders_now,
           SUM(p.variable_margin) AS margin_before_store_cost_now,
           COUNT(*) FILTER (WHERE cu.experiment_group = 'control') AS control_orders,
           SUM(p.variable_margin) FILTER (WHERE cu.experiment_group = 'control') AS control_margin
    FROM pm AS p
    JOIN cust AS cu USING (customer_id)
    WHERE p.period = 'Night'
    GROUP BY p.city
),
city_cost AS (
    SELECT city,
           COUNT(*) * (DATE_DIFF('day', DATE '2026-09-28', DATE '2026-11-22') + 1)
                    * (SELECT night_store_cost_per_store_per_night_inr FROM cost) AS store_cost
    FROM read_csv_auto('data/stores.csv')
    WHERE night_enabled
    GROUP BY city
),
by_city AS (
    SELECT n.city,
           n.orders_now,
           n.margin_before_store_cost_now - k.store_cost AS margin_now,
           n.control_orders * 1.0 / u.control_users * u.users AS orders_if_fee_restored,
           n.control_margin / u.control_users * u.users - k.store_cost AS margin_if_fee_restored
    FROM night_city AS n
    JOIN users_city AS u USING (city)
    JOIN city_cost AS k USING (city)
)
SELECT COALESCE(city, 'All cities') AS city,
       SUM(orders_now) AS orders_now,
       ROUND(SUM(margin_now)) AS margin_now_inr,
       ROUND(SUM(orders_if_fee_restored)) AS orders_if_fee_restored,
       ROUND(SUM(margin_if_fee_restored)) AS margin_if_fee_restored_inr,
       ROUND(SUM(margin_if_fee_restored) - SUM(margin_now)) AS improvement_inr
FROM by_city
GROUP BY GROUPING SETS ((city), ())
ORDER BY (city = 'All cities'), city;