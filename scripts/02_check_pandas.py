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


def check(name, sql_value, pandas_value, tol=0.005):
    ok = abs(float(sql_value) - float(pandas_value)) < tol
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

# Q6b build-up by hour band (all cities), Q6c break-even, Q6d fee-restored scenario, Q6e refund sensitivity
band = pd.cut(p["hour_ist"], [-1, 3, 11, 17, 23], labels=["1 Night 00-03", "2 Morning 04-11", "3 Afternoon 12-17", "4 Evening 18-23"])
p["store_cost"] = 0.0
p.loc[night.index, "store_cost"] = total_fixed / len(night)
p["margin_after_store_cost"] = p["variable_margin"] - p["store_cost"]
for row in sql["q06b_margin_buildup"]:
    if row["city"] == "All cities":
        check(f"Q6b {row['hour_band']}", row["margin_per_order"], p[band == row["hour_band"]]["margin_after_store_cost"].mean())

assign = pd.read_csv("data/experiment_assignment.csv").set_index("customer_id")["experiment_group"]
night = night.assign(group=night["customer_id"].map(assign))
for row in sql["q06c_break_even"]:
    g = night if row["experiment_group"] == "all" else night[night["group"] == row["experiment_group"]]
    check(f"Q6c margin {row['experiment_group']}", row["avg_variable_margin"], g["variable_margin"].mean())
    check(f"Q6c break-even {row['experiment_group']}", row["break_even_orders"], store_night_cost / g["variable_margin"].mean(), tol=0.06)

customers = pd.read_csv("data/customers.csv").set_index("customer_id")
cust = customers.join(assign.rename("group"))
now_total, restored_total = 0.0, 0.0
for city in night_stores["city"].unique():
    c_fixed = (night_stores["city"] == city).sum() * nights * store_night_cost
    n_city = night[night["city"] == city]
    users = cust[cust["city"] == city]
    control_users = (users["group"] == "control").sum()
    control_margin = n_city[n_city["group"] == "control"]["variable_margin"].sum()
    now_total += n_city["variable_margin"].sum() - c_fixed
    restored_total += control_margin / control_users * len(users) - c_fixed
all_row = [r for r in sql["q06d_fee_restored"] if r["city"] == "All cities"][0]
check("Q6d margin now (INR)", all_row["margin_now_inr"], now_total, tol=1)
check("Q6d margin if fee restored (INR)", all_row["margin_if_fee_restored_inr"], restored_total, tol=1)

p["after_refunds"] = p["variable_margin"] - cost["gross_margin_on_goods"] * p["refund_amount"]
for row in sql["q06e_refund_sensitivity"]:
    g = p[p["period"] == row["period"]]
    fixed = total_fixed if row["period"] == "Night" else 0
    check(f"Q6e margin after refunds {row['period']}", row["margin_per_order_after_refunds"], (g["after_refunds"].sum() - fixed) / len(g))

print("\nAll checks passed.")