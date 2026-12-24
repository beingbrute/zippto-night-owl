-- Per-order margin inputs. Every rate comes from the cost files, nothing is typed in by hand.
-- Run after 00_setup.sql (the runner runs the 0*.sql files in order).

CREATE OR REPLACE VIEW cost AS
SELECT * FROM read_json_auto('data/cost_sheet.json');

CREATE OR REPLACE VIEW rider AS
SELECT hour, rider_cost_per_order FROM read_csv_auto('data/cost_rider_by_hour.csv');

-- pm = p plus revenue and variable costs per order (before the night store cost).
-- net revenue = 22% of (GMV - discount) + delivery fee
-- variable margin = net revenue - rider cost for the order's IST hour - packaging
CREATE OR REPLACE VIEW pm AS
SELECT p.*,
       c.gross_margin_on_goods * (p.gmv - p.discount) + p.delivery_fee AS net_revenue,
       r.rider_cost_per_order AS rider_cost,
       c.packaging_cost_per_order AS packaging_cost,
       c.gross_margin_on_goods * (p.gmv - p.discount) + p.delivery_fee
         - r.rider_cost_per_order - c.packaging_cost_per_order AS variable_margin
FROM p
JOIN rider r ON r.hour = p.hour_ist
CROSS JOIN cost c;