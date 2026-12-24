"""Step 5, part 1: build the slim order-level file the dashboard reads.

One row per delivered order (all 16 weeks), with margin already worked out per order.
Night store cost is allocated at the store-night level: 2,300 rupees for each night-enabled
store on each night since launch, split equally over the orders that store took that night.
Because the cost sits on each order, any filter (city, store, week, group) adds up correctly.

Reads output/orders_clean.csv, output/refunds_clean.csv and the files in data/.
Writes dashboard/orders_slim.csv.gz (small enough to commit; data/ and output/ are git-ignored).
"""
import json
from pathlib import Path

import pandas as pd

o = pd.read_csv("output/orders_clean.csv", parse_dates=["created_ist"])
r = pd.read_csv("output/refunds_clean.csv", usecols=["linked_order_id", "gmv"])
rider = pd.read_csv("data/cost_rider_by_hour.csv")
cost = json.loads(Path("data/cost_sheet.json").read_text())
assign = pd.read_csv("data/experiment_assignment.csv")

# Refund attached to its parent order (refund rows are negative, so flip the sign)
refund = (-r.groupby("linked_order_id")["gmv"].sum()).rename("refund_amount")
o = o.merge(refund, left_on="order_id", right_index=True, how="left")
o["refund_amount"] = o["refund_amount"].fillna(0.0)

o = o.merge(rider, left_on="hour_ist", right_on="hour", how="left", validate="many_to_one")
o = o.merge(assign[["customer_id", "experiment_group"]], on="customer_id", how="left", validate="many_to_one")
assert o["rider_cost_per_order"].notna().all() and o["experiment_group"].notna().all()

o["net_revenue"] = cost["gross_margin_on_goods"] * (o["gmv"] - o["discount"]) + o["delivery_fee"]
o["packaging_cost"] = cost["packaging_cost_per_order"]
o["variable_margin"] = o["net_revenue"] - o["rider_cost_per_order"] - o["packaging_cost"]

# Night store cost per order, at store-night level (night orders since launch only)
o["date"] = o["created_ist"].dt.date.astype(str)
night = o["is_night"] & o["since_launch"]
sn_orders = o[night].groupby(["store_id", "date"])["order_id"].transform("count")
o["night_store_cost"] = 0.0
o.loc[night, "night_store_cost"] = cost["night_store_cost_per_store_per_night_inr"] / sn_orders
o["margin"] = o["variable_margin"] - o["night_store_cost"]

bands = pd.cut(o["hour_ist"], bins=[-1, 3, 11, 17, 23],
               labels=["Night 00-03", "Morning 04-11", "Afternoon 12-17", "Evening 18-23"])
o["hour_band"] = bands.astype(str)
o["on_time"] = (o["delivered_minutes"] <= o["promised_minutes"]).astype(int)
o["period"] = o["is_night"].map({True: "Night", False: "Day"})

keep = ["order_id", "customer_id", "date", "week", "hour_ist", "hour_band", "period", "since_launch",
        "city", "store_id", "experiment_group", "gmv", "discount", "delivery_fee", "refund_amount",
        "net_revenue", "rider_cost_per_order", "packaging_cost", "variable_margin",
        "night_store_cost", "margin", "on_time"]
out = o[keep].copy()
for col in ["gmv", "discount", "delivery_fee", "refund_amount", "net_revenue", "rider_cost_per_order",
            "variable_margin", "night_store_cost", "margin"]:
    out[col] = out[col].round(4)

Path("dashboard").mkdir(exist_ok=True)
out.to_csv("dashboard/orders_slim.csv.gz", index=False, compression="gzip")

size_mb = Path("dashboard/orders_slim.csv.gz").stat().st_size / 1e6
print(f"{len(out):,} rows, {size_mb:.1f} MB")
sl = out[out["since_launch"]]
print("Net GMV by city since launch:")
print((sl["gmv"] - sl["refund_amount"]).groupby(sl["city"]).sum().round(2).sort_values(ascending=False).to_string())
for p, g in sl.groupby("period"):
    print(f"{p}: orders {len(g):,}, margin per order {g['margin'].mean():.2f}")
print("Total night store cost allocated:", round(sl["night_store_cost"].sum(), 1))


# Assigned users per city and experiment group (the denominator for the experiment charts)
cust = pd.read_csv("data/customers.csv")
sizes = assign.merge(cust[["customer_id", "city"]], on="customer_id").groupby(["city", "experiment_group"]).size()
sizes.rename("assigned_users").reset_index().to_csv("dashboard/assigned_users.csv", index=False)
print("Assigned users written:", int(sizes.sum()))