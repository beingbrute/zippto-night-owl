-- Builds the tables every question uses. Run first.
-- One row per delivered order since launch, with its refund (if any) attached.

CREATE OR REPLACE VIEW orders AS
SELECT * FROM read_csv_auto('output/orders_clean.csv');

-- Refund rows are negative; flip the sign and link each to its parent order.
CREATE OR REPLACE VIEW refunds AS
SELECT linked_order_id AS order_id, -gmv AS refund_amount
FROM read_csv_auto('output/refunds_clean.csv');

-- p = delivered orders since launch (28 Sep 2026 00:00 IST), the base for Q2 to Q9.
-- A refund is counted with its parent order's city, period and launch date.
CREATE OR REPLACE VIEW p AS
SELECT o.order_id, o.customer_id, o.store_id, o.city, o.gmv, o.discount, o.delivery_fee,
       o.promised_minutes, o.delivered_minutes, o.hour_ist,
       CASE WHEN o.is_night THEN 'Night' ELSE 'Day' END AS period,
       o.delivered_minutes <= o.promised_minutes AS on_time,
       COALESCE(r.refund_amount, 0) AS refund_amount
FROM orders o
LEFT JOIN refunds r ON r.order_id = o.order_id
WHERE o.since_launch;