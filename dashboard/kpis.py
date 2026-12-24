"""The headline numbers for whatever orders are passed in (one row per delivered order).

Columns used: order_id, customer_id, gmv, refund_amount, margin, on_time (1 = on time, 0 = late).
"""


def kpis(df):
    n = len(df)
    if n == 0:
        return None

    orders_per_customer = df.groupby("customer_id").size()

    return {
        "orders": n,
        "gmv": df["gmv"].sum(),
        "net_gmv": df["gmv"].sum() - df["refund_amount"].sum(),
        "aov": df["gmv"].mean(),
        "margin_per_order": df["margin"].mean(),
        "total_margin": df["margin"].sum(),
        "repeat_rate": (orders_per_customer >= 2).mean() * 100,
        "on_time": df["on_time"].mean() * 100,
    }