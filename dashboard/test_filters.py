"""Checks apply_filters() on the real order file. Run: pytest dashboard"""
from pathlib import Path

import pandas as pd

from filters import apply_filters
from kpis import kpis

orders = pd.read_csv(Path(__file__).parent / "orders_slim.csv.gz")
ALL_CITIES = sorted(orders["city"].unique())
ALL_BANDS = ["Night 00-03", "Morning 04-11", "Afternoon 12-17", "Evening 18-23"]
ALL_GROUPS = ["control", "free_delivery"]


def test_everything_selected_keeps_all_rows():
    out = apply_filters(orders, ALL_CITIES, ALL_BANDS, (1, 16), ALL_GROUPS)
    assert len(out) == 316981


def test_night_hyderabad_weeks_9_to_16_matches_q7():
    out = apply_filters(orders, ["Hyderabad"], ["Night 00-03"], (9, 16), ALL_GROUPS)
    k = kpis(out)
    assert k["orders"] == 5061
    assert round(k["margin_per_order"], 2) == -52.14


def test_week_range_includes_both_ends():
    out = apply_filters(orders, ALL_CITIES, ALL_BANDS, (3, 5), ALL_GROUPS)
    assert sorted(out["week"].unique()) == [3, 4, 5]


def test_groups_split_night_orders_as_in_q12():
    night = ["Night 00-03"]
    control = apply_filters(orders, ALL_CITIES, night, (9, 16), ["control"])
    free = apply_filters(orders, ALL_CITIES, night, (9, 16), ["free_delivery"])
    assert (len(control), len(free)) == (13589, 15754)


def test_night_before_launch_is_empty_and_kpis_is_none():
    out = apply_filters(orders, ALL_CITIES, ["Night 00-03"], (1, 8), ALL_GROUPS)
    assert len(out) == 0
    assert kpis(out) is None


def test_nothing_selected_in_a_filter_returns_no_rows():
    assert len(apply_filters(orders, [], ALL_BANDS, (1, 16), ALL_GROUPS)) == 0