"""Checks kpis() against numbers already worked out in SQL (Q2 to Q8). Run: pytest dashboard"""
from pathlib import Path

import pandas as pd
import pytest

from kpis import kpis

orders = pd.read_csv(Path(__file__).parent / "orders_slim.csv.gz")
since = orders[orders["since_launch"]]


def test_night_since_launch_matches_sql():
    k = kpis(since[since["period"] == "Night"])
    assert k["orders"] == 29343                      # Q3
    assert round(k["aov"], 2) == 475.08              # Q4
    assert round(k["on_time"], 4) == 80.3122         # Q5
    assert round(k["margin_per_order"], 2) == -21.52 # Q6
    assert round(k["repeat_rate"], 4) == 85.7159     # Q8


def test_day_since_launch_matches_sql():
    k = kpis(since[since["period"] == "Day"])
    assert k["orders"] == 144383
    assert round(k["aov"], 2) == 575.30
    assert round(k["on_time"], 4) == 66.5840
    assert round(k["margin_per_order"], 2) == 97.17


def test_net_gmv_by_city_matches_q2():
    got = {c: round(kpis(g)["net_gmv"], 2) for c, g in since.groupby("city")}
    assert got == {"Bengaluru": 32123771.74, "Mumbai": 29164027.49,
                   "Gurugram": 17017372.66, "Hyderabad": 16815852.52}


def test_hyderabad_night_margin_matches_q7():
    k = kpis(since[(since["city"] == "Hyderabad") & (since["period"] == "Night")])
    assert round(k["margin_per_order"], 2) == -52.14


def test_empty_selection_returns_none():
    assert kpis(orders.iloc[0:0]) is None