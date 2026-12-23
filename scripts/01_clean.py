"""Step 1: clean orders.csv for the Zippto Night Owl analysis.

Every step prints a before/after row count and writes counts.json (M1 evidence).
Run from the repo root:  python scripts/01_clean.py
"""
import json
from pathlib import Path

import pandas as pd

DATA = Path("data")
OUT = Path("output")
OUT.mkdir(exist_ok=True)

counts = {}


def log(step, before, after, note=""):
    counts[step] = {"before": int(before), "after": int(after), "removed_or_changed": int(before - after), "note": note}
    print(f"{step:<34} before={before:>8,} after={after:>8,} diff={before - after:>7,}  {note}")


o = pd.read_csv(DATA / "orders.csv", dtype=str, keep_default_na=False)
raw_rows = len(o)
counts["raw_rows"] = raw_rows
print("raw rows:", f"{raw_rows:,}")

# ---------------------------------------------------------------- numeric types
for c in ["gmv", "discount", "delivery_fee", "promised_minutes"]:
    o[c] = pd.to_numeric(o[c])
o["delivered_minutes"] = pd.to_numeric(o["delivered_minutes"].replace("", pd.NA))
o["is_test"] = o["is_test"].eq("True")

# ---------------------------------------------------------------- 1. timestamps -> IST (Q11)
is_utc = o["created_at"].str.endswith("Z")
counts["raw_rows_with_utc_timestamp"] = int(is_utc.sum())
print("rows stamped in UTC (end with Z):", f"{is_utc.sum():,}", "| source_system of those:", o.loc[is_utc, "source_system"].unique().tolist())
ts_utc = pd.to_datetime(o.loc[is_utc, "created_at"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
ts_ist = pd.to_datetime(o.loc[~is_utc, "created_at"])
o["created_ist"] = pd.concat([ts_utc, ts_ist]).sort_index()
counts["utc_rows_whose_ist_date_differs_from_utc_date"] = int(
    (pd.to_datetime(o.loc[is_utc, "created_at"], utc=True).dt.tz_localize(None).dt.date != ts_utc.dt.date).sum()
)

# ---------------------------------------------------------------- 2. city spellings
CITY_MAP = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
o["city_raw"] = o["city"]
o["city"] = o["city_raw"].str.strip().str.lower().map(CITY_MAP)
assert o["city"].notna().all(), o.loc[o["city"].isna(), "city_raw"].unique()
counts["rows_with_non_canonical_city_spelling"] = int((o["city"] != o["city_raw"]).sum())
counts["distinct_city_spellings_raw"] = int(o["city_raw"].nunique())
print("rows with a non-canonical city spelling:", f"{counts['rows_with_non_canonical_city_spelling']:,}", "of", o["city_raw"].nunique(), "spellings")

# cross-check city against the store's city
stores = pd.read_csv(DATA / "stores.csv")
store_city = o["store_id"].map(stores.set_index("store_id")["city"])
counts["rows_where_city_disagrees_with_store_city"] = int((store_city != o["city"]).sum())
print("rows where cleaned city != stores.csv city:", counts["rows_where_city_disagrees_with_store_city"])
assert counts["rows_where_city_disagrees_with_store_city"] == 0, "city mapping disagrees with stores.csv"

# ---------------------------------------------------------------- 3. refunds are negative rows linked by '-R'
o["is_refund_row"] = o["order_id"].str.endswith("-R")
o["linked_order_id"] = o["order_id"].str.removesuffix("-R")
assert (o["is_refund_row"] == (o["status"] == "REFUNDED")).all()

# ---------------------------------------------------------------- 4. duplicates
before = len(o)
dups = o.duplicated(["order_id", "status"], keep=False)
counts["rows_in_duplicate_groups"] = int(dups.sum())
exact_dups = o.drop(columns=["created_ist", "city"]).duplicated(keep="first")  # raw full-row duplicates
counts["exact_full_row_duplicates_raw"] = int(exact_dups.sum())
o = o.sort_values(["order_id", "status", "source_system"]).drop_duplicates(["order_id", "status"], keep="first").sort_index()
log("dedup on (order_id,status)", before, len(o), "same order logged twice (app + legacy_pos, mixed spellings)")
counts["duplicate_rows_removed"] = before - len(o)

# ---------------------------------------------------------------- 5. test orders
before = len(o)
test_ids = set(o.loc[o["is_test"], "order_id"].str.removesuffix("-R"))
o = o[~o["linked_order_id"].isin(test_ids)]
log("remove test orders", before, len(o), "is_test = True (and any refund rows linked to them)")

# ---------------------------------------------------------------- 6. status
print("\nstatus after dedup+test:", o["status"].value_counts().to_dict())
before = len(o)
delivered = o[o["status"] == "DELIVERED"].copy()
log("keep DELIVERED only (orders)", before, len(delivered) + 0, "cancelled and refund rows set aside")
refunds = o[o["status"] == "REFUNDED"].copy()
counts["delivered_orders_clean"] = len(delivered)
counts["refund_rows_clean"] = len(refunds)
counts["cancelled_rows_clean"] = int((o["status"] == "CANCELLED").sum())

# refund linkage sanity
linked = refunds["linked_order_id"].isin(delivered["order_id"])
counts["refund_rows_linked_to_a_delivered_order"] = int(linked.sum())
counts["refund_rows_orphaned"] = int((~linked).sum())
print("refund rows linked to a delivered order:", f"{linked.sum():,}", "| orphaned:", int((~linked).sum()))
assert counts["refund_rows_orphaned"] == 0, "some refund rows have no delivered parent order"

# ---------------------------------------------------------------- derived fields
delivered["hour_ist"] = delivered["created_ist"].dt.hour
delivered["is_night"] = delivered["hour_ist"].between(0, 3)  # 00:00 <= t < 04:00
delivered["week"] = ((delivered["created_ist"].dt.normalize() - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
delivered["since_launch"] = delivered["created_ist"] >= pd.Timestamp("2026-09-28 00:00:00")

delivered.to_csv(OUT / "orders_clean.csv", index=False)
refunds.to_csv(OUT / "refunds_clean.csv", index=False)
with open(OUT / "counts.json", "w") as f:
    json.dump(counts, f, indent=2)

print("\nQ1 delivered orders after cleaning:", f"{len(delivered):,}")
print("Q10 duplicate rows removed:", f"{counts['duplicate_rows_removed']:,}")
print("Q11 raw rows with UTC timestamps:", f"{counts['raw_rows_with_utc_timestamp']:,}")
print("date range IST:", delivered["created_ist"].min(), "->", delivered["created_ist"].max())