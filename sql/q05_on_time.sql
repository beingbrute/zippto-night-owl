-- Q5: on-time % (delivered within the promised minutes, so <=) for night and day.
SELECT
    period,
    ROUND(100.0 * AVG(on_time::INT), 4) AS on_time_pct
FROM p
GROUP BY period
ORDER BY period;