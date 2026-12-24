-- SENSITIVITY (an assumption, not a result): margin per order after refunds.
-- Assumption: a refund reverses the same 22% goods margin Zippto keeps on that GMV; other costs are already spent.
-- Night store cost is spread over night orders exactly as in Q6.
WITH store_cost AS (
    SELECT COUNT(*) * (DATE_DIFF('day', DATE '2026-09-28', DATE '2026-11-22') + 1)
                    * (SELECT night_store_cost_per_store_per_night_inr FROM cost) AS total_store_cost
    FROM read_csv_auto('data/stores.csv')
    WHERE night_enabled
)
SELECT
    period,
    COUNT(*) AS orders,
    ROUND(AVG(variable_margin), 2) AS variable_margin_before_refunds,
    ROUND(AVG((SELECT gross_margin_on_goods FROM cost) * refund_amount), 2) AS refund_cost_per_order,
    ROUND((SUM(variable_margin - (SELECT gross_margin_on_goods FROM cost) * refund_amount)
           - CASE WHEN period = 'Night' THEN (SELECT total_store_cost FROM store_cost) ELSE 0 END) / COUNT(*), 2)
        AS margin_per_order_after_refunds
FROM pm
GROUP BY period
ORDER BY period;