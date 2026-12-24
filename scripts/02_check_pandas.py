"""Step 2 second check: recompute Q2-Q9 in pandas and compare with the SQL answers.
Run after 02_run_sql.py, from the repo root:  python scripts/02_check_pandas.py
"""
import json

import pandas as pd

sql = json.load(open("output/answers_step2.json"))

orders = pd.read_csv("output/orders_clean.csv")
refunds = pd.read_csv("output/refunds_clean.csv")

# p = delivered orders since launch, with each order's refund attached (refund counted with its parent order)
refund_by_order = -refunds.set_index("linked_order_id")["gmv"]
p = orders[orders["since_launch"]].copy()
p["refund_amount"] = p["order_id"].map(refund_by_order).fillna(0)
p["period"] = p["is_night"].map({True: "Night", False: "Day"})
p["on_time"] = p["delivered_minutes"] <= p["promised_minutes"]


def check(name, sql_value, pandas_value):
    ok = abs(float(sql_value) - float(pandas_value)) < 0.005
    print(("OK   " if ok else "FAIL ") + f"{name}: sql={sql_value} pandas={round(pandas_value, 4)}")
    assert ok, name


# Q2 net GMV by city
net = (p["gmv"] - p["refund_amount"]).groupby(p["city"]).sum()
for row in sql["q02_net_gmv_by_city"]:
    check(f"Q2 {row['city']}", row["net_gmv"], net[row["city"]])

# Q3 night share
check("Q3 night share %", sql["q03_night_share"][0]["night_share_pct"], 100 * (p["period"] == "Night").mean())

# Q4 AOV by period
aov = p.groupby("period")["gmv"].mean()
for row in sql["q04_aov"]:
    check(f"Q4 AOV {row['period']}", row["aov"], aov[row["period"]])

# Q5 on-time % by period
ot = p.groupby("period")["on_time"].mean() * 100
for row in sql["q05_on_time"]:
    check(f"Q5 on-time {row['period']}", row["on_time_pct"], ot[row["period"]])

# Q8 night repeat rate
per_customer = p[p["period"] == "Night"].groupby("customer_id").size()
check("Q8 night customers", sql["q08_night_repeat"][0]["night_customers"], len(per_customer))
check("Q8 repeat %", sql["q08_night_repeat"][0]["night_repeat_rate_pct"], 100 * (per_customer >= 2).mean())

# Q9 refund rate by period
rr = p.groupby("period")["refund_amount"].sum() / p.groupby("period")["gmv"].sum() * 100
for row in sql["q09_refund_rate"]:
    check(f"Q9 refund rate {row['period']}", row["refund_rate_pct"], rr[row["period"]])

# Q6 / Q7 margin per order (rebuilt from the cost files, without the SQL views)
cost = json.load(open("data/cost_sheet.json"))
rider = pd.read_csv("data/cost_rider_by_hour.csv").set_index("hour")["rider_cost_per_order"]
stores = pd.read_csv("data/stores.csv")
nights = (pd.Timestamp("2026-11-22") - pd.Timestamp("2026-09-28")).days + 1
store_night_cost = cost["night_store_cost_per_store_per_night_inr"]
p["variable_margin"] = (
    cost["gross_margin_on_goods"] * (p["gmv"] - p["discount"]) + p["delivery_fee"]
    - p["hour_ist"].map(rider) - cost["packaging_cost_per_order"]
)
night = p[p["period"] == "Night"]
night_stores = stores[stores["night_enabled"]]

total_fixed = len(night_stores) * nights * store_night_cost
for row in sql["q06_margin_per_order"]:
    if row["period"] == "Day":
        expected = p[p["period"] == "Day"]["variable_margin"].mean()
    else:
        expected = (night["variable_margin"].sum() - total_fixed) / len(night)
    check(f"Q6 margin per order {row['period']}", row["margin_per_order"], expected)

for row in sql["q07_worst_night_city"]:
    city_orders = night[night["city"] == row["city"]]
    city_fixed = (night_stores["city"] == row["city"]).sum() * nights * store_night_cost
    check(f"Q7 margin {row['city']}", row["margin_per_order"], (city_orders["variable_margin"].sum() - city_fixed) / len(city_orders))

print("\nAll checks passed.")