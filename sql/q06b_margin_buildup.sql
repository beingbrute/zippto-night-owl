-- M2: margin build-up per order by hour band and city (and all cities), since launch.
-- Build-up: goods margin + delivery fee - rider cost - packaging - night store cost = margin per order.
-- Hour bands are our own grouping: Night 0-3 (the launch window), Morning 4-11, Afternoon 12-17, Evening 18-23.
WITH city_cost AS (
    SELECT city,
           COUNT(*) * (DATE_DIFF('day', DATE '2026-09-28', DATE '2026-11-22') + 1)
                    * (SELECT night_store_cost_per_store_per_night_inr FROM cost) AS total_store_cost
    FROM read_csv_auto('data/stores.csv')
    WHERE night_enabled
    GROUP BY city
),
night_counts AS (
    SELECT city, COUNT(*) AS n FROM pm WHERE period = 'Night' GROUP BY city
),
per_order AS (
    SELECT
        pm.city,
        CASE WHEN pm.hour_ist BETWEEN 0 AND 3   THEN '1 Night 00-03'
             WHEN pm.hour_ist BETWEEN 4 AND 11  THEN '2 Morning 04-11'
             WHEN pm.hour_ist BETWEEN 12 AND 17 THEN '3 Afternoon 12-17'
             ELSE '4 Evening 18-23' END AS hour_band,
        pm.gmv,
        pm.net_revenue - pm.delivery_fee AS goods_margin,
        pm.delivery_fee,
        pm.rider_cost,
        pm.packaging_cost,
        CASE WHEN pm.period = 'Night' THEN cc.total_store_cost / nc.n ELSE 0 END AS store_cost
    FROM pm
    LEFT JOIN city_cost AS cc ON cc.city = pm.city
    LEFT JOIN night_counts AS nc ON nc.city = pm.city
)
SELECT
    hour_band,
    COALESCE(city, 'All cities') AS city,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov,
    ROUND(AVG(goods_margin), 2) AS goods_margin,
    ROUND(AVG(delivery_fee), 2) AS delivery_fee,
    ROUND(AVG(rider_cost), 2) AS rider_cost,
    ROUND(AVG(packaging_cost), 2) AS packaging,
    ROUND(AVG(store_cost), 2) AS night_store_cost,
    ROUND(AVG(goods_margin + delivery_fee - rider_cost - packaging_cost - store_cost), 2) AS margin_per_order
FROM per_order
GROUP BY GROUPING SETS ((hour_band, city), (hour_band))
ORDER BY hour_band, (city IS NOT NULL), city;