"""Run from the project root after cleaning. Compare free delivery with control."""
from pathlib import Path
import duckdb
import pandas as pd
from scipy.stats import norm

db = duckdb.connect()
for setup in sorted(Path("sql").glob("0*.sql")):
    db.execute(setup.read_text(encoding="utf-8"))

# Retain every assigned customer. Each customer's orders move together.
users = db.execute("""
    WITH night AS (
        SELECT customer_id, COUNT(*) AS n, SUM(gmv) AS basket,
               SUM(variable_margin) AS contribution
        FROM pm WHERE period = 'Night' GROUP BY customer_id
    )
    SELECT a.customer_id, a.experiment_group, 1 AS assigned,
           CAST(night.n IS NOT NULL AS INTEGER) AS buyer,
           COALESCE(night.n, 0) AS orders_count,
           COALESCE(night.basket, 0) AS gmv,
           COALESCE(night.contribution, 0) AS margin
    FROM read_csv_auto('data/experiment_assignment.csv') a
    LEFT JOIN night USING (customer_id)
""").df()
assert len(users) == users.customer_id.nunique() == 42000
assert users.orders_count.sum() == 29343

def estimate(group, numerator, denominator):
    """Ratio of totals and customer-level delta-method sampling variance."""
    x, y = group[numerator], group[denominator]
    rate = x.sum() / y.sum()
    # Linearise the ratio around the observed means, one residual per user.
    residual = (x - rate * y) / y.mean()
    return rate, residual.var(ddof=1) / len(group)

control = users[users.experiment_group == "control"]
free = users[users.experiment_group == "free_delivery"]
assert (len(control), len(free)) == (20902, 21098)

rows = []
for label, numerator, denominator, scale in [
    ("Conversion (%)", "buyer", "assigned", 100),
    ("Orders/user", "orders_count", "assigned", 1),
    ("Orders/buyer", "orders_count", "buyer", 1),
    ("AOV (INR)", "gmv", "orders_count", 1),
    ("Variable margin/order (INR)", "margin", "orders_count", 1),
    ("Variable margin/user (INR)", "margin", "assigned", 1),
]:
    c, vc = estimate(control, numerator, denominator)
    f, vf = estimate(free, numerator, denominator)
    # Independent groups. Conversion differences are in percentage points.
    diff = (f - c) * scale
    se = (vc + vf) ** 0.5 * scale
    width = norm.ppf(0.975) * se
    p = 2 * norm.sf(abs(diff / se))
    rows.append([label, c * scale, f * scale, diff, diff - width, diff + width, p])

results = pd.DataFrame(rows, columns=["metric", "control", "free", "diff", "low95", "high95", "p"])
results.to_csv("output/customer_intervals.csv", index=False)
print(results.to_string(index=False))
