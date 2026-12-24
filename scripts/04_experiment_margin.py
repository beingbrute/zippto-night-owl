"""Step 4, part 4: does free delivery pay? Uncertainty around margin per assigned user.

Uses the same SQL views as the question files (so the margin rules live in one place),
then computes the confidence interval in Python. One row per assigned user.
Writes output/experiment_margin.json.
"""
import json
import math
from pathlib import Path

import duckdb
from scipy import stats

Z = 1.959964

con = duckdb.connect()
for f in sorted(Path("sql").glob("0*.sql")):
    con.execute(f.read_text())

users = con.execute("""
    SELECT a.customer_id, a.experiment_group,
           COALESCE(SUM(pm.variable_margin), 0) AS night_margin,
           COUNT(pm.order_id) AS night_orders
    FROM read_csv_auto('data/experiment_assignment.csv') a
    LEFT JOIN pm ON pm.customer_id = a.customer_id AND pm.period = 'Night'
    GROUP BY a.customer_id, a.experiment_group
""").df()

ctl = users[users["experiment_group"] == "control"]
trt = users[users["experiment_group"] == "free_delivery"]
n0, n1 = len(ctl), len(trt)

m0, m1 = ctl["night_margin"].mean(), trt["night_margin"].mean()
se = math.sqrt(ctl["night_margin"].var(ddof=1) / n0 + trt["night_margin"].var(ddof=1) / n1)
diff = m1 - m0
p = stats.ttest_ind(trt["night_margin"], ctl["night_margin"], equal_var=False).pvalue

# What that gap means in rupees for the whole free-delivery group, over the test window
total_gap = diff * n1

res = {
    "margin_per_user": {"control": m0, "free_delivery": m1},
    "diff": {"est": diff, "ci_low": diff - Z * se, "ci_high": diff + Z * se},
    "p": p,
    "free_group_total_gap_inr": {"est": total_gap, "ci_low": (diff - Z * se) * n1, "ci_high": (diff + Z * se) * n1},
}
Path("output").mkdir(exist_ok=True)
Path("output/experiment_margin.json").write_text(json.dumps(res, indent=2, default=float))

print(f"Night variable margin per assigned user: control {m0:.2f}, free {m1:.2f}")
print(f"Difference {diff:.2f} (95% CI {diff - Z * se:.2f} to {diff + Z * se:.2f}), p = {p:.2e}")
g = res["free_group_total_gap_inr"]
print(f"Across the free-delivery group: {g['est']:,.0f} INR (95% CI {g['ci_low']:,.0f} to {g['ci_high']:,.0f})")