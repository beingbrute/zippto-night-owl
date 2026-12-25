-- Count extra copies before excluding test records or statuses.
SELECT COUNT(*) - COUNT(DISTINCT (order_id, status)) AS duplicate_rows
FROM read_csv_auto('data/orders.csv', all_varchar = true);
