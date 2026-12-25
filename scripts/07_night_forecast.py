"""Bonus B: 4-week night demand forecast with an uncertainty range.

Method (kept deliberately simple, only 8 weeks of night data exist):
  1. Weekly night orders since launch (launch weeks 1 to 8, week 1 starts 28 Sep 2026).
  2. Forecast = average of the last `window` weeks, held flat for the next 4 weeks.
  3. Backtest: for every possible cut-off, forecast up to 4 weeks ahead, compare with what happened.
  4. Compare windows on the SAME cut-offs (4 or more weeks of history), so no window is judged on easier cases.
     Pick the window with the lowest average absolute % error.
  5. Range = 80th percentile of the absolute % errors of the chosen window over all its cut-offs (up and down).
Writes output/night_forecast.csv, output/night_forecast.json and dashboard/night_forecast.csv.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

LAUNCH = pd.Timestamp("2026-09-28")
HORIZON = 4

o = pd.read_csv("output/orders_clean.csv", usecols=["is_night", "created_ist", "since_launch"])
n = o[o["is_night"] & o["since_launch"]].copy()
day = pd.to_datetime(n["created_ist"]).dt.normalize()
n["lw"] = ((day - LAUNCH).dt.days // 7) + 1                 # launch week 1..8
y = n.groupby("lw").size().sort_index()
assert list(y.index) == list(range(1, 9)), "expected 8 full launch weeks"
y = y.to_numpy(dtype=float)


def backtest(window, first_cutoff=None):
    rows = []
    for k in range(first_cutoff or window, len(y)):        # k = weeks of history available
        level = y[k - window:k].mean()
        for h in range(1, min(HORIZON, len(y) - k) + 1):
            actual = y[k + h - 1]
            rows.append((k, h, level, actual, (level - actual) / actual))
    return pd.DataFrame(rows, columns=["history_weeks", "ahead", "forecast", "actual", "pct_err"])


results = {}
for w in (1, 2, 3, 4):
    bt = backtest(w, first_cutoff=4)
    results[w] = {"n": len(bt), "mean_abs_pct_err": bt["pct_err"].abs().mean() * 100,
                  "bias_orders": (bt["forecast"] - bt["actual"]).mean()}
best = min(results, key=lambda w: results[w]["mean_abs_pct_err"])

bt = backtest(best)
band = np.percentile(bt["pct_err"].abs(), 80)               # 80% of backtest errors were this small or smaller
level = y[-best:].mean()

weeks = pd.DataFrame({
    "launch_week": range(9, 9 + HORIZON),
    "week_start": [(LAUNCH + pd.Timedelta(days=7 * (w - 1))).date() for w in range(9, 9 + HORIZON)],
})
weeks["forecast"] = round(level)
weeks["low"] = round(level * (1 - band))
weeks["high"] = round(level * (1 + band))
weeks["per_night"] = round(level / 7)

Path("output").mkdir(exist_ok=True)
weeks.to_csv("output/night_forecast.csv", index=False)

# Copy for the dashboard: 8 weeks of actuals, then the 4 forecast weeks with their range
hist = pd.DataFrame({"launch_week": range(1, 9), "kind": "actual", "orders": y, "low": np.nan, "high": np.nan})
fut = weeks.assign(kind="forecast", orders=weeks["forecast"])[["launch_week", "kind", "orders", "low", "high"]]
pd.concat([hist, fut]).to_csv("dashboard/night_forecast.csv", index=False)

Path("output/night_forecast.json").write_text(json.dumps(
    {"window_chosen": best, "backtests": results, "band_pct": band * 100, "level": level,
     "weekly_history": y.tolist()}, indent=2, default=float))

print("Weekly night orders (launch weeks 1-8):", [int(v) for v in y])
print("Backtest by window (weeks averaged):")
for w, r in results.items():
    print(f"  {w}: mean abs error {r['mean_abs_pct_err']:.2f}%, bias {r['bias_orders']:+.0f} orders, {r['n']} forecasts")
print(f"Window chosen: {best} week(s). Level = {level:.0f} night orders a week")
print(f"Range: +/-{band * 100:.1f}% (80th percentile of {len(bt)} backtest errors)")
print(weeks.to_string(index=False))