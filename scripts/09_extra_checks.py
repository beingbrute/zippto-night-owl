"""Two numbers quoted in the report that the earlier scripts do not produce.
Run from the project root after cleaning:  python scripts/09_extra_checks.py

1. How many raw rows get a different night flag once UTC timestamps are converted to IST.
   Compare reading every raw timestamp as if it were already IST with converting only the rows that end in Z.
2. Randomised effect of free delivery on daytime orders since launch.
   Day orders per assigned user (users with no day order count as 0), free delivery minus control.
Writes output/extra_checks.json.
"""
import json
from pathlib import Path

import duckdb
import pandas as pd
from scipy.stats import norm

# ---- 1. night-flag changes from the UTC conversion -------------------------------------------
raw = pd.read_csv("data/orders.csv", dtype=str)
stamp = raw["created_at"]
is_utc = stamp.str.endswith("Z")
naive = pd.to_datetime(stamp.str.replace("Z", "", regex=False), format="mixed")   # wall-clock reading, no conversion
ist = naive.where(~is_utc, naive + pd.Timedelta(hours=5, minutes=30))           # Z rows moved to IST
night_naive = naive.dt.hour < 4
night_ist = ist.dt.hour < 4
flag_changes = int((night_naive != night_ist).sum())

# ---- 2. daytime orders, free delivery vs control ---------------------------------------------
db = duckdb.connect()
for setup in sorted(Path("sql").glob("0*.sql")):
    db.execute(setup.read_text(encoding="utf-8"))
users = db.execute("""
    WITH day AS (
        SELECT customer_id, COUNT(*) AS day_orders FROM p WHERE period = 'Day' GROUP BY customer_id
    )
    SELECT a.experiment_group, COALESCE(day.day_orders, 0) AS day_orders
    FROM read_csv_auto('data/experiment_assignment.csv') a
    LEFT JOIN day USING (customer_id)
""").df()
assert len(users) == 42000
control = users.loc[users.experiment_group == "control", "day_orders"]
free = users.loc[users.experiment_group == "free_delivery", "day_orders"]
diff = free.mean() - control.mean()
se = (free.var(ddof=1) / len(free) + control.var(ddof=1) / len(control)) ** 0.5
low, high = diff - norm.ppf(0.975) * se, diff + norm.ppf(0.975) * se
p_value = 2 * norm.sf(abs(diff / se))

result = {
    "utc_rows": int(is_utc.sum()),
    "rows_whose_night_flag_changes": flag_changes,
    "day_orders_per_user_control": round(control.mean(), 4),
    "day_orders_per_user_free": round(free.mean(), 4),
    "day_orders_diff": round(diff, 4),
    "day_orders_ci_low": round(low, 4),
    "day_orders_ci_high": round(high, 4),
    "day_orders_p": round(p_value, 3),
}
Path("output").mkdir(exist_ok=True)
Path("output/extra_checks.json").write_text(json.dumps(result, indent=2))
for k, v in result.items():
    print(f"{k}: {v}")
