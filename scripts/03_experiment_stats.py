"""Step 4: is the experiment balanced, and is the night-order lift real?

Reads the cleaned orders, the assignment file and customers. One row per assigned
user, so users with zero night orders count in the denominator.
Writes output/experiment_stats.json.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

LAUNCH = pd.Timestamp("2026-09-28")
Z = 1.959964  # 95% two-sided

a = pd.read_csv("data/experiment_assignment.csv")
c = pd.read_csv("data/customers.csv", parse_dates=["signup_date"])
o = pd.read_csv("output/orders_clean.csv", usecols=["customer_id", "is_night", "since_launch"])

u = a.merge(c, on="customer_id", validate="one_to_one")
u["free"] = (u["experiment_group"] == "free_delivery").astype(int)
u["tenure_days"] = (LAUNCH - u["signup_date"]).dt.days

night = o[o["is_night"] & o["since_launch"]].groupby("customer_id").size()
pre = o[~o["since_launch"]].groupby("customer_id").size()
u["night_orders"] = u["customer_id"].map(night).fillna(0)
u["pre_orders"] = u["customer_id"].map(pre).fillna(0)

ctl = u[u["free"] == 0]
trt = u[u["free"] == 1]
res = {}

# ---- 1. Balance checks ----
res["users"] = {"control": len(ctl), "free_delivery": len(trt)}
res["srm_p"] = stats.binomtest(len(trt), len(u), 0.5).pvalue
res["city_chi2_p"] = stats.chi2_contingency(pd.crosstab(u["experiment_group"], u["city"]))[1]
res["pre_orders_welch_p"] = stats.ttest_ind(trt["pre_orders"], ctl["pre_orders"], equal_var=False).pvalue
res["tenure_welch_p"] = stats.ttest_ind(trt["tenure_days"], ctl["tenure_days"], equal_var=False).pvalue
res["tenure_vs_night_corr"] = u["tenure_days"].corr(u["night_orders"])

# ---- 2. Q12 lift and its uncertainty (delta method, per-user variance) ----
n0, n1 = len(ctl), len(trt)
r0, r1 = ctl["night_orders"].mean(), trt["night_orders"].mean()
v0, v1 = ctl["night_orders"].var(ddof=1), trt["night_orders"].var(ddof=1)

diff = r1 - r0
se_diff = math.sqrt(v0 / n0 + v1 / n1)
lift = r1 / r0 - 1
se_lift = math.sqrt(v1 / n1 / r0**2 + (r1**2) * v0 / n0 / r0**4)

res["night_orders_per_user"] = {"control": r0, "free_delivery": r1}
res["diff_per_user"] = {"est": diff, "ci_low": diff - Z * se_diff, "ci_high": diff + Z * se_diff}
res["lift_pct"] = {"est": 100 * lift, "ci_low": 100 * (lift - Z * se_lift), "ci_high": 100 * (lift + Z * se_lift)}
res["lift_welch_p"] = stats.ttest_ind(trt["night_orders"], ctl["night_orders"], equal_var=False).pvalue

# Same lift after adjusting for tenure (simple regression), as a robustness check
X = np.column_stack([np.ones(len(u)), u["free"], u["tenure_days"]])
beta = np.linalg.lstsq(X, u["night_orders"], rcond=None)[0]
res["diff_adj_for_tenure"] = beta[1]

# ---- 3. Where does the lift come from? Orders vs. buying at all ----
buy0, buy1 = (ctl["night_orders"] > 0).sum(), (trt["night_orders"] > 0).sum()
res["night_buyer_share_pct"] = {"control": 100 * buy0 / n0, "free_delivery": 100 * buy1 / n1}
res["night_buyer_two_prop_p"] = stats.chi2_contingency([[buy0, n0 - buy0], [buy1, n1 - buy1]], correction=False)[1]

Path("output").mkdir(exist_ok=True)
Path("output/experiment_stats.json").write_text(json.dumps(res, indent=2, default=float))

# ---- print ----
print("Users:", res["users"])
print(f"Sample-ratio p = {res['srm_p']:.3f}   city mix p = {res['city_chi2_p']:.3f}")
print(f"Pre-launch orders p = {res['pre_orders_welch_p']:.3f}   tenure p = {res['tenure_welch_p']:.4f}"
      f"   tenure vs night orders r = {res['tenure_vs_night_corr']:.4f}")
print(f"Night orders per user: control {r0:.6f}, free {r1:.6f}")
d = res["diff_per_user"]
print(f"Difference {d['est']:.4f} (95% CI {d['ci_low']:.4f} to {d['ci_high']:.4f}), p = {res['lift_welch_p']:.2e}")
l = res["lift_pct"]
print(f"Lift {l['est']:.2f}% (95% CI {l['ci_low']:.2f}% to {l['ci_high']:.2f}%)")
print(f"Difference after tenure adjustment: {res['diff_adj_for_tenure']:.4f}")
b = res["night_buyer_share_pct"]
print(f"Share of users with any night order: control {b['control']:.3f}%, free {b['free_delivery']:.3f}%"
      f", p = {res['night_buyer_two_prop_p']:.3f}")