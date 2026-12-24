-- Q2: net GMV (GMV minus refunds) by city since launch, ranked.
SELECT
    city,
    ROUND(SUM(gmv - refund_amount), 2) AS net_gmv
FROM p
GROUP BY city
ORDER BY net_gmv DESC;