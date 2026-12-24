-- Q4: average order value (GMV) for night and day orders since launch.
SELECT
    period,
    ROUND(AVG(gmv), 2) AS aov
FROM p
GROUP BY period
ORDER BY period;