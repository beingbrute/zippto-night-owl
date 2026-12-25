"""Bonus A: do night buyers order more during the day? Is the before/after gap more than chance?

Base: all 42,000 customers (customers with no orders count as zero).
Night buyer = at least one night order since launch (28 Sep 2026).
Daytime orders are counted before launch (weeks 1 to 8) and after launch (weeks 9 to 16).
Writes output/bonus_day_orders.json.
"""
import json
import math
from pathlib import Path

import pandas as pd
from scipy import stats

Z = 1.959964

c = pd.read_csv("data/customers.csv")
o = pd.read_csv("output/orders_clean.csv", usecols=["customer_id", "is_night", "since_launch"])

night_buyers = set(o[o["is_night"] & o["since_launch"]]["customer_id"])
c["night_buyer"] = c["customer_id"].isin(night_buyers)

day_before = o[~o["since_launch"]].groupby("customer_id").size()          # no night orders before launch
day_after = o[(~o["is_night"]) & o["since_launch"]].groupby("customer_id").size()
c["before"] = c["customer_id"].map(day_before).fillna(0)
c["after"] = c["customer_id"].map(day_after).fillna(0)
c["change"] = c["after"] - c["before"]

nb = c[c["night_buyer"]]
ot = c[~c["night_buyer"]]

res = {
    "customers": {"night_buyers": len(nb), "others": len(ot)},
    "day_orders_before": {"night_buyers": nb["before"].mean(), "others": ot["before"].mean()},
    "day_orders_after": {"night_buyers": nb["after"].mean(), "others": ot["after"].mean()},
    "change": {"night_buyers": nb["change"].mean(), "others": ot["change"].mean()},
    "p_before": stats.ttest_ind(nb["before"], ot["before"], equal_var=False).pvalue,
    "p_after": stats.ttest_ind(nb["after"], ot["after"], equal_var=False).pvalue,
}

# Gap between the two groups' changes (night buyers minus others) with a 95% interval
gap = nb["change"].mean() - ot["change"].mean()
se = math.sqrt(nb["change"].var(ddof=1) / len(nb) + ot["change"].var(ddof=1) / len(ot))
res["gap_in_change"] = {"est": gap, "ci_low": gap - Z * se, "ci_high": gap + Z * se,
                        "p": stats.ttest_ind(nb["change"], ot["change"], equal_var=False).pvalue}

# Sensitivity: what if the base is only customers who ordered at all since launch?
active = c[c["customer_id"].isin(set(o[o["since_launch"]]["customer_id"]))]
res["active_only_after"] = {
    "customers": len(active),
    "night_buyers": active[active["night_buyer"]]["after"].mean(),
    "others": active[~active["night_buyer"]]["after"].mean(),
}

Path("output").mkdir(exist_ok=True)
Path("output/bonus_day_orders.json").write_text(json.dumps(res, indent=2, default=float))

print(f"Customers: {len(nb):,} night buyers, {len(ot):,} others")
print(f"Daytime orders per customer BEFORE launch: night buyers {res['day_orders_before']['night_buyers']:.4f}, "
      f"others {res['day_orders_before']['others']:.4f} (p = {res['p_before']:.3f})")
print(f"Daytime orders per customer AFTER launch:  night buyers {res['day_orders_after']['night_buyers']:.4f}, "
      f"others {res['day_orders_after']['others']:.4f} (p = {res['p_after']:.3f})")
print(f"Change after minus before: night buyers {res['change']['night_buyers']:+.4f}, others {res['change']['others']:+.4f}")
g = res["gap_in_change"]
print(f"Gap in change (night buyers minus others): {g['est']:+.4f} (95% CI {g['ci_low']:+.4f} to {g['ci_high']:+.4f}), p = {g['p']:.3f}")
a = res["active_only_after"]
print(f"If only customers with any order since launch are counted ({a['customers']:,}): "
      f"night buyers {a['night_buyers']:.4f}, others {a['others']:.4f}")