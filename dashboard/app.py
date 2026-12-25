"""Zippto Night Owl dashboard: are late-night orders making or losing money?

Reads dashboard/orders_slim.csv.gz (one row per delivered order, margin already worked out)
and dashboard/assigned_users.csv (experiment group sizes). Every number on the page is
calculated from the rows left after the sidebar filters.
"""
import math
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ask import answer
from filters import apply_filters
from kpis import kpis

HERE = Path(__file__).parent
LAUNCH_WEEK = 9          # week 1 starts Mon 3 Aug 2026, so launch (28 Sep) opens week 9
BAND_ORDER = ["Night 00-03", "Morning 04-11", "Afternoon 12-17", "Evening 18-23"]


@st.cache_data
def load_data():
    orders = pd.read_csv(HERE / "orders_slim.csv.gz", parse_dates=["date"])
    users = pd.read_csv(HERE / "assigned_users.csv")
    return orders, users


@st.cache_data
def load_forecast():
    return pd.read_csv(HERE / "night_forecast.csv")


def show_value(metric, v):
    """A number from the chat, written the way the headline tiles write it."""
    if metric == "orders":
        return f"{int(v):,}"
    if metric in ("repeat_rate", "on_time"):
        return f"{v:.1f}%"
    if metric in ("aov", "margin_per_order"):
        return inr(v, 2)
    return inr(v)


def inr(x, decimals=0):
    """Rupee amount with the minus sign in front: -₹64.74, not ₹-64.74."""
    sign = "-" if x < 0 else ""
    return f"{sign}₹{abs(x):,.{decimals}f}"


def forecast_tab(orders):
    """The forecast tab. It does not use the sidebar filters."""
    st.caption("This forecast covers all night orders in all four cities. The sidebar filters do not apply here.")
    fc = load_forecast()
    actual = fc[fc["kind"] == "actual"]
    fut = fc[fc["kind"] == "forecast"]
    # the forecast line starts from the last actual week so the chart reads as one line
    joined = pd.concat([actual.tail(1), fut])
    fig = go.Figure()
    fig.add_scatter(x=fut["launch_week"], y=fut["high"], mode="lines", line={"width": 0},
                    showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=fut["launch_week"], y=fut["low"], mode="lines", line={"width": 0}, fill="tonexty",
                    fillcolor="rgba(99,110,250,0.2)", name="Range from past forecast errors (80%)", hoverinfo="skip")
    fig.add_scatter(x=actual["launch_week"], y=actual["orders"], mode="lines+markers", name="Actual")
    fig.add_scatter(x=joined["launch_week"], y=joined["orders"], mode="lines+markers",
                    line={"dash": "dash"}, name="Forecast")
    fig.update_layout(xaxis_title="Week since launch (week 9 = 23 Nov to 29 Nov)",
                      yaxis_title="Night orders per week", yaxis_rangemode="tozero")
    st.plotly_chart(fig, width="stretch")
    low, high, level = int(fut["low"].iloc[0]), int(fut["high"].iloc[0]), int(fut["orders"].iloc[0])
    st.write(f"Forecast for the next 4 weeks: about {level:,} night orders a week "
             f"(about {level // 7:,} a night), range {low:,} to {high:,}.")
    st.caption("Method: the last week's level held flat for 4 weeks. Chosen because it had the lowest error "
               "when forecasts were tested on past weeks. The range comes from how far those tests missed "
               "(80% of misses were within 6.4%). Only 8 weeks of night data exist, so the range is "
               "deliberately wide, and it cannot see events outside those 8 weeks.")
    night_rows = orders[orders["period"] == "Night"]
    per_store_night = level / 7 / night_rows["store_id"].nunique()
    exact = 2300 / night_rows["variable_margin"].mean()
    needed = math.ceil(exact)          # whole orders: 47 would fall short, so round up
    st.write(f"What it means for the money: at this level a night-enabled store handles about "
             f"{per_store_night:.0f} orders a night. At the current average of "
             f"{inr(night_rows['variable_margin'].mean(), 2)} margin per night order (before store cost), a store "
             f"needs at least {needed} orders a night to cover its ₹2,300 nightly cost ({exact:.1f} before rounding up). If nothing changes, "
             f"night stores stay below break-even.")


def ask_tab(orders):
    """The chat tab. It does not use the sidebar filters: the question sets its own."""
    st.write("Type a question. It is read with fixed keywords (no AI model), calculated from the same "
             "order data and the same formulas as the rest of this page, and the page shows how it was read.")
    st.caption("Try: margin per order in Hyderabad at night since launch / how many orders in Mumbai in week 12 / "
               "repeat rate at night / on-time rate in the morning / total margin for free delivery since launch / "
               "average order value before launch. Name a number (orders, GMV, average order value, margin per "
               "order, total margin, repeat rate, on-time); cities, hour bands, weeks and experiment groups "
               "are optional. Weeks are 1 to 16 and week 9 is the launch week.")
    question = st.text_input("Your question", placeholder="margin per order in Hyderabad at night since launch")
    if question:
        r = answer(question, orders)
        if not r["ok"]:
            st.warning(r["message"])
        else:
            st.metric(r["label"][0].upper() + r["label"][1:], show_value(r["metric"], r["value"]))
            every_city = len(r["cities"]) == orders["city"].nunique()
            st.write("**How I read your question**")
            st.write(f"- Number: {r['label']}")
            st.write(f"- Cities: {'all' if every_city else ', '.join(r['cities'])}")
            st.write(f"- Hour bands: {'all' if len(r['bands']) == 4 else ', '.join(r['bands'])}")
            st.write(f"- Weeks: {r['weeks'][0]} to {r['weeks'][1]}")
            st.write(f"- Experiment groups: {', '.join(r['groups'])} (the group each customer was assigned to)")
            st.caption(f"Based on {r['orders']:,} delivered orders. Repeat rate is the share of customers with "
                       "2 or more orders inside the selection. Margin includes the night store cost.")


def main():
    st.set_page_config(page_title="Zippto Night Owl", layout="wide")
    orders, users = load_data()

    st.title("Zippto Night Owl: are late-night orders making or losing money?")
    st.caption("Delivered orders, 3 Aug to 22 Nov 2026. The night service launched 28 Sep (week 9). "
               "Margin = net revenue minus rider, packaging and night store cost.")

    # ---- Sidebar filters ----
    st.sidebar.header("Filters")
    cities = st.sidebar.multiselect("City", sorted(orders["city"].unique()), default=sorted(orders["city"].unique()))
    bands = st.sidebar.multiselect("Hour band", BAND_ORDER, default=BAND_ORDER)
    weeks = st.sidebar.slider("Week (9 = launch week)", 1, 16, (1, 16))
    groups = st.sidebar.multiselect("Experiment group", ["control", "free_delivery"],
                                    default=["control", "free_delivery"])
    st.sidebar.caption("Before week 9 nobody had free delivery, so the group split only matters from week 9.")

    df = apply_filters(orders, cities, bands, weeks, groups)
    k = kpis(df)
    if k is None:
        st.warning("No orders match these filters. The forecast and the chat do not use the sidebar filters.")
        tab_forecast, tab_ask = st.tabs(["Night demand forecast", "Ask the data"])
        with tab_forecast:
            forecast_tab(orders)
        with tab_ask:
            ask_tab(orders)
        return

    # ---- Headline numbers ----
    c1, c2, c3 = st.columns(3)
    c1.metric("Orders", f"{k['orders']:,}")
    c2.metric("GMV", inr(k["gmv"]), help=f"Net of refunds: {inr(k['net_gmv'])}")
    c3.metric("Average order value", inr(k["aov"], 2))
    c4, c5, c6 = st.columns(3)
    c4.metric("Margin per order", inr(k["margin_per_order"], 2),
              help="Includes the night store cost, spread over each store-night's orders.")
    c5.metric("Repeat rate", f"{k['repeat_rate']:.1f}%",
              help="Share of customers in the selection with 2 or more orders in the selection.")
    c6.metric("On-time", f"{k['on_time']:.1f}%",
              help="Delivered within the promised minutes. Night promises 15, day promises 10.")

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Overview", "Drill-down: city, store, day", "Experiment", "Night demand forecast", "Ask the data"])

    # ---- Tab 1: overview ----
    with tab1:
        left, right = st.columns(2)
        by_band = df.groupby("hour_band").agg(orders=("order_id", "count"), margin=("margin", "mean")).reset_index()
        fig = px.bar(by_band, x="hour_band", y="margin", category_orders={"hour_band": BAND_ORDER},
                     labels={"hour_band": "Hour band", "margin": "Margin per order (₹)"},
                     title="Margin per order by hour band")
        left.plotly_chart(fig, width="stretch")
        weekly = df.groupby(["week", "period"])["margin"].mean().reset_index()
        fig = px.line(weekly, x="week", y="margin", color="period", markers=True,
                      labels={"week": "Week", "margin": "Margin per order (₹)"},
                      title="Margin per order by week")
        right.plotly_chart(fig, width="stretch")
        city_band = df.groupby(["city", "hour_band"])["margin"].mean().reset_index()
        fig = px.bar(city_band, x="city", y="margin", color="hour_band", barmode="group",
                     category_orders={"hour_band": BAND_ORDER},
                     labels={"margin": "Margin per order (₹)", "city": "City", "hour_band": "Hour band"},
                     title="Margin per order by city and hour band")
        st.plotly_chart(fig, width="stretch")

    # ---- Tab 2: drill-down ----
    with tab2:
        st.write("Pick a city, then a store, to see where the money is made or lost.")
        by_city = df.groupby("city").apply(lambda g: pd.Series(kpis(g))).reset_index()
        st.dataframe(by_city[["city", "orders", "gmv", "aov", "margin_per_order", "repeat_rate", "on_time"]]
                     .round(2), hide_index=True, width="stretch")
        city = st.selectbox("City", sorted(df["city"].unique()))
        in_city = df[df["city"] == city]
        by_store = in_city.groupby("store_id").apply(lambda g: pd.Series(kpis(g))).reset_index()
        st.dataframe(by_store[["store_id", "orders", "gmv", "aov", "margin_per_order", "total_margin", "on_time"]]
                     .round(2).sort_values("margin_per_order"), hide_index=True, width="stretch")
        store = st.selectbox("Store", sorted(in_city["store_id"].unique()))
        daily = in_city[in_city["store_id"] == store].groupby("date").agg(
            orders=("order_id", "count"), margin=("margin", "sum")).reset_index()
        fig = px.line(daily, x="date", y="margin", title=f"{store}: daily margin (₹)",
                      labels={"margin": "Margin (₹)", "date": "Date"})
        st.plotly_chart(fig, width="stretch")

    # ---- Tab 3: experiment ----
    with tab3:
        st.write("Night orders per 1,000 assigned users, by experiment group and week since launch. "
                 "The city and week filters apply; the hour band is fixed to night.")
        night = orders[(orders["period"] == "Night") & orders["city"].isin(cities)
                       & orders["week"].between(max(weeks[0], LAUNCH_WEEK), weeks[1])]
        size = users[users["city"].isin(cities)].groupby("experiment_group")["assigned_users"].sum()
        wk = night.groupby(["week", "experiment_group"]).size().reset_index(name="night_orders")
        wk["per_1000"] = 1000 * wk["night_orders"] / wk["experiment_group"].map(size)
        wk["launch_week"] = wk["week"] - (LAUNCH_WEEK - 1)
        fig = px.line(wk, x="launch_week", y="per_1000", color="experiment_group", markers=True,
                      labels={"launch_week": "Week since launch", "per_1000": "Night orders per 1,000 users"})
        st.plotly_chart(fig, width="stretch")
        post = df[df["week"] >= LAUNCH_WEEK]
        if post.empty:
            st.info("The experiment started in week 9. Widen the week filter to include week 9 or later.")
        else:
            grp = post.groupby(["experiment_group", "period"]).apply(lambda g: pd.Series(kpis(g))).reset_index()
            st.dataframe(grp[["experiment_group", "period", "orders", "aov", "margin_per_order", "on_time"]].round(2),
                         hide_index=True, width="stretch")
        # Per assigned user, over the selected weeks (the number the CFO decision rests on)
        per_user = night.groupby("experiment_group").agg(
            orders=("order_id", "count"), variable_margin=("variable_margin", "sum"))
        per_user["night_orders_per_user"] = per_user["orders"] / size
        per_user["variable_margin_per_user"] = per_user["variable_margin"] / size
        st.write("Per assigned user (before the shared store cost, which is the same for both groups):")
        st.dataframe(per_user[["night_orders_per_user", "variable_margin_per_user"]].round(4),
                     width="stretch")
        st.caption("Free delivery lifted night orders, but the lift shrank week by week and each free order "
                   "gives up the ₹25 fee, so margin per assigned user fell.")

    with tab4:
        forecast_tab(orders)

    with tab5:
        ask_tab(orders)


main()