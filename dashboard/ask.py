"""Ask the data: read a typed question, work out what is being asked, answer it from the dashboard data.

No AI model is used. The question is matched against fixed keywords, the answer is worked out with
the same apply_filters() and kpis() functions the rest of the dashboard uses, and the page shows how the
question was read so the answer can be checked.
"""
import re

from filters import apply_filters
from kpis import kpis

BAND_WORDS = {
    "night": "Night 00-03",
    "morning": "Morning 04-11",
    "afternoon": "Afternoon 12-17",
    "evening": "Evening 18-23",
}


def find_cities(question, all_cities):
    """Cities named in the question, spelled as in the data. Case does not matter."""
    q = question.lower()
    return [c for c in all_cities if c.lower() in q]


DAY_BANDS = ["Morning 04-11", "Afternoon 12-17", "Evening 18-23"]
DAY_WORDS = ("daytime", "day time", "during the day")


def find_bands(question):
    """Hour bands named in the question, spelled as in the data. 'Daytime' means the three non-night bands."""
    q = question.lower()
    found = [band for word, band in BAND_WORDS.items() if word in q]
    if any(w in q for w in DAY_WORDS):
        found += [b for b in DAY_BANDS if b not in found]
    return found


METRIC_WORDS = [
    ("average order value", "aov"),
    ("aov", "aov"),
    ("net gmv", "net_gmv"),
    ("net of refunds", "net_gmv"),
    ("gmv", "gmv"),
    ("repeat", "repeat_rate"),
    ("on-time", "on_time"),
    ("on time", "on_time"),
    ("total margin", "total_margin"),
    ("margin", "margin_per_order"),
    ("orders", "orders"),
]


METRIC_LABELS = {
    "orders": "orders",
    "gmv": "GMV (before refunds)",
    "net_gmv": "net GMV (after refunds)",
    "aov": "average order value",
    "margin_per_order": "margin per order",
    "total_margin": "total margin",
    "repeat_rate": "repeat rate",
    "on_time": "on-time rate",
}


def find_metric(question):
    """Which number is being asked for. The first keyword found wins, so the order of the list matters."""
    q = question.lower()
    for word, metric in METRIC_WORDS:
        if word in q:
            return metric
    return None


def find_weeks(question):
    """Week range named in the question, as (first, last). Weeks are the dashboard's weeks: 1 to 16, week 9 = launch week.

    Understands: 'before launch', 'since launch' / 'after launch', 'week 12', 'weeks 9 to 12', 'weeks 9-12'.
    No week named means all 16 weeks. A week outside 1 to 16 gives None.
    """
    q = question.lower()
    if "before launch" in q or "pre-launch" in q:
        return (1, 8)
    if "since launch" in q or "after launch" in q or "post-launch" in q:
        return (9, 16)
    m = re.search(r"weeks?\s*(\d+)(?:\s*(?:-|to|–)\s*(\d+))?", q)
    if m:
        first = int(m.group(1))
        last = int(m.group(2)) if m.group(2) else first
        first, last = sorted((first, last))
        if first < 1 or last > 16:
            return None          # a week that does not exist: say so, do not guess
        return (first, last)
    return (1, 16)


GROUP_WORDS = {
    "free delivery": "free_delivery",
    "free_delivery": "free_delivery",
    "control": "control",
}
ALL_GROUPS = ["control", "free_delivery"]
ALL_BANDS = list(BAND_WORDS.values())


def find_groups(question):
    """Experiment groups named in the question, spelled as in the data."""
    q = question.lower()
    found = []
    for word, group in GROUP_WORDS.items():
        if word in q and group not in found:
            found.append(group)
    return found


PLACE_OK = {"the", "all", "total", "week", "weeks", "launch", "each", "every", "both", "free", "control",
            "overall", "general", "daytime", "day"}


def find_unknown_place(question, all_cities):
    """A word after 'in' or 'at' that the chat does not understand, such as a city that is not in the data."""
    q = question.lower()
    known = {c.lower() for c in all_cities} | set(BAND_WORDS) | PLACE_OK
    for word in re.findall(r"\b(?:in|at)\s+([a-z]+)", q):
        if word not in known:
            return word
    return None


def answer(question, orders):
    """Read the question, apply the matching filters, return the number and how the question was read."""
    all_cities = sorted(orders["city"].unique())
    metric = find_metric(question)
    weeks = find_weeks(question)
    if metric is None:
        return {"ok": False, "message": "I could not tell which number you want. Name one of: orders, GMV, "
                "average order value, margin per order, total margin, repeat rate, on-time."}
    if weeks is None:
        return {"ok": False, "message": "Weeks run from 1 to 16 (week 9 is the launch week)."}
    unknown = find_unknown_place(question, all_cities)
    if unknown:
        return {"ok": False, "message": f"I do not have data for '{unknown}'. The cities in the data are "
                f"{', '.join(all_cities)}. I can also filter by hour band, week (1 to 16) and experiment group."}
    cities = find_cities(question, all_cities) or all_cities
    bands = find_bands(question) or ALL_BANDS
    groups = find_groups(question) or ALL_GROUPS
    df = apply_filters(orders, cities, bands, weeks, groups)
    k = kpis(df)
    if k is None:
        return {"ok": False, "message": "No orders match that combination."}
    return {"ok": True, "metric": metric, "label": METRIC_LABELS[metric], "value": k[metric], "orders": k["orders"],
            "cities": cities, "bands": bands, "weeks": weeks, "groups": groups}