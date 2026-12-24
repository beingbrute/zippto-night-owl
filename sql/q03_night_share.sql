-- Q3: share of orders since launch that are night orders (%).
SELECT
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE period = 'Night')
        / COUNT(*), 4
    ) AS night_share_pct
FROM p;