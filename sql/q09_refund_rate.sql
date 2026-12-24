-- Q9: refunded GMV as % of GMV, for night and day orders since launch.
SELECT
    period,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 4) AS refund_rate_pct
FROM p
GROUP BY period
ORDER BY period;