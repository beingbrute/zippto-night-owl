-- Count raw rows before conversion to IST.
SELECT COUNT(*) AS utc_rows
FROM read_csv_auto('data/orders.csv', all_varchar = true)
WHERE created_at LIKE '%Z';
