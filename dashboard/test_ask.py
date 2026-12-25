"""Tests for ask.py. The expected numbers are ones already confirmed by the SQL answers."""
from pathlib import Path

import pandas as pd
import pytest

from ask import answer, find_bands, find_cities, find_groups, find_metric, find_weeks

CITIES = ["Bengaluru", "Gurugram", "Hyderabad", "Mumbai"]


@pytest.fixture(scope="module")
def orders():
    return pd.read_csv(Path(__file__).parent / "orders_slim.csv.gz", parse_dates=["date"])


def test_city_found_whatever_the_case():
    assert find_cities("margin per order in hyderabad at night", CITIES) == ["Hyderabad"]
    assert find_cities("MUMBAI and Bengaluru", CITIES) == ["Bengaluru", "Mumbai"]
    assert find_cities("orders overall", CITIES) == []


def test_bands_found():
    assert find_bands("orders at night") == ["Night 00-03"]
    assert find_bands("morning and evening") == ["Morning 04-11", "Evening 18-23"]
    assert find_bands("orders overall") == []


@pytest.mark.parametrize("question, metric", [
    ("repeat rate of orders in mumbai", "repeat_rate"),
    ("total margin in bengaluru", "total_margin"),
    ("margin per order at night", "margin_per_order"),
    ("how many orders at night", "orders"),
    ("what is the average order value", "aov"),
    ("on time rate at night", "on_time"),
    ("hello", None),
])
def test_metric_order_of_keywords(question, metric):
    assert find_metric(question) == metric


@pytest.mark.parametrize("question, weeks", [
    ("orders overall", (1, 16)),
    ("orders since launch", (9, 16)),
    ("orders before launch", (1, 8)),
    ("gmv in week 12", (12, 12)),
    ("orders in weeks 9 to 12", (9, 12)),
    ("orders in weeks 12-9", (9, 12)),
    ("orders in week 30", None),
])
def test_weeks(question, weeks):
    assert find_weeks(question) == weeks


def test_groups():
    assert find_groups("orders for free delivery") == ["free_delivery"]
    assert find_groups("control group orders") == ["control"]
    assert find_groups("orders") == []


def test_hyderabad_night_since_launch_matches_the_sql_answers(orders):
    r = answer("margin per order in hyderabad at night since launch", orders)
    assert r["ok"] and r["orders"] == 5061
    assert round(r["value"], 2) == -52.14
    t = answer("total margin hyderabad night since launch", orders)
    assert round(t["value"], 2) == -263896.16


def test_whole_dataset_and_night_numbers(orders):
    assert answer("how many orders", orders)["value"] == 316981
    assert round(answer("average order value at night", orders)["value"], 2) == 475.08
    assert round(answer("on-time rate at night", orders)["value"], 2) == 80.31
    assert round(answer("repeat rate at night", orders)["value"], 2) == 85.72


def test_questions_that_cannot_be_answered_say_so(orders):
    assert answer("hello", orders)["ok"] is False
    assert answer("orders in week 30", orders)["ok"] is False


# ---- Regression tests: wrong answers found by testing the live chat, each now fixed ----

def test_net_gmv_is_read_as_net_of_refunds(orders):
    net = answer("net gmv in mumbai since launch", orders)
    gross = answer("gmv in mumbai since launch", orders)
    assert net["metric"] == "net_gmv"
    assert round(net["value"], 2) == 29164027.49          # the SQL answer for Mumbai
    assert gross["value"] > net["value"]


def test_unknown_city_is_refused_not_ignored(orders):
    r = answer("orders in delhi", orders)
    assert r["ok"] is False and "delhi" in r["message"]
    assert answer("orders in october", orders)["ok"] is False
    assert answer("orders in the morning", orders)["ok"] is True       # words we do understand still work
    assert answer("how many orders in total", orders)["ok"] is True


def test_daytime_means_the_three_non_night_bands(orders):
    assert find_bands("daytime orders") == ["Morning 04-11", "Afternoon 12-17", "Evening 18-23"]
    assert answer("daytime orders since launch", orders)["value"] == 144383      # 173,726 all minus 29,343 night


def test_whole_week_number_is_read(orders):
    assert find_weeks("orders in week 100") is None
    assert find_weeks("orders in week 10") == (10, 10)
    assert answer("orders in week 100", orders)["ok"] is False


# ---- Second round: other ways of wording the same questions, found by a second test of the live chat ----

@pytest.mark.parametrize("question", ["orders for delhi", "delhi orders", "orders from delhi", "orders in noida"])
def test_places_not_in_the_data_are_refused_however_they_are_worded(orders, question):
    assert answer(question, orders)["ok"] is False


def test_other_names_for_cities_in_the_data_work(orders):
    assert answer("orders in bangalore at night", orders)["cities"] == ["Bengaluru"]
    assert answer("gurgaon orders", orders)["cities"] == ["Gurugram"]
    assert answer("orders in bombay", orders)["cities"] == ["Mumbai"]


def test_standalone_day_means_daytime_but_per_day_is_not_daytime(orders):
    assert answer("day orders since launch", orders)["value"] == 144383
    assert find_bands("orders per day") == []


@pytest.mark.parametrize("question", ["orders per day", "which city has the worst margin", "night vs day orders",
                                      "margin by city", "weekly orders"])
def test_breakdowns_rankings_and_comparisons_are_refused(orders, question):
    r = answer(question, orders)
    assert r["ok"] is False and "one number" in r["message"]


@pytest.mark.parametrize("question", ["night orders for free-delivery users", "night orders for free_delivery users",
                                      "night orders for free delivery users"])
def test_free_delivery_written_with_a_hyphen_or_underscore(orders, question):
    assert find_groups(question) == ["free_delivery"]
    assert answer(question, orders)["value"] == 15754        # night orders from the free-delivery group


@pytest.mark.parametrize("question, weeks", [
    ("orders in weeks 9 and 10", (9, 10)),
    ("orders in week 9 and week 10", (9, 10)),
    ("orders in week 9, 10", (9, 10)),
    ("orders in weeks 9, 10 and 11", (9, 11)),
    ("orders in weeks 9 to 10", (9, 10)),
])
def test_weeks_written_as_a_list_in_a_row(orders, question, weeks):
    assert find_weeks(question) == weeks
    assert answer(question, orders)["weeks"] == weeks


def test_two_weeks_listed_give_the_two_weeks_together(orders):
    assert answer("orders in weeks 9 and 10", orders)["value"] == 43863


@pytest.mark.parametrize("question", ["orders in weeks 9 and 12", "orders in weeks 1, 3 and 5"])
def test_separate_weeks_are_refused_not_guessed(orders, question):
    r = answer(question, orders)
    assert r["ok"] is False and "follow each other" in r["message"]


def test_a_listed_week_that_does_not_exist_is_refused(orders):
    assert find_weeks("orders in weeks 9 and 100") is None
    assert answer("orders in weeks 9 and 100", orders)["ok"] is False


@pytest.mark.parametrize("question", ["night orders per user since launch", "orders per customer",
                                      "margin per user at night", "orders per hour"])
def test_per_user_and_per_hour_numbers_are_refused(orders, question):
    r = answer(question, orders)
    assert r["ok"] is False and "one number for one selection" in r["message"]


def test_margin_per_order_is_still_answered(orders):
    assert answer("margin per order at night since launch", orders)["ok"] is True
