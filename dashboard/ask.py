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


CITY_ALIASES = {"bangalore": "Bengaluru", "bombay": "Mumbai", "gurgaon": "Gurugram"}   # other common spellings
OTHER_PLACES = ["new delhi", "delhi", "chennai", "kolkata", "pune", "ahmedabad", "jaipur", "lucknow", "noida",
                "ghaziabad", "faridabad", "chandigarh", "surat", "indore", "bhopal", "kanpur", "nagpur",
                "kochi", "patna", "goa"]                                                  # real places, not in the data


def find_cities(question, all_cities):
    """Cities named in the question, spelled as in the data. Case does not matter; common alternative spellings work."""
    q = question.lower()
    named = {c for c in all_cities if c.lower() in q}
    for alias, city in CITY_ALIASES.items():
        if re.search(rf"\b{alias}\b", q) and city in all_cities:
            named.add(city)
    return [c for c in all_cities if c in named]


DAY_BANDS = ["Morning 04-11", "Afternoon 12-17", "Evening 18-23"]
DAY_WORDS = ("daytime", "day time", "during the day")


def find_bands(question):
    """Hour bands named in the question, spelled as in the data. 'Daytime' means the three non-night bands."""
    q = question.lower()
    found = [band for word, band in BAND_WORDS.items() if word in q]
    standalone_day = re.search(r"(?<!per )(?<!each )(?<!every )(?<!by )(?<!a )\bday\b", q)   # 'day orders', not 'per day'
    if any(w in q for w in DAY_WORDS) or standalone_day:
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


NOT_IN_A_ROW = "not in a row"        # weeks named one by one that do not make one block, e.g. 'weeks 9 and 12'


def find_weeks(question):
    """Week range named in the question, as (first, last). Weeks are the dashboard's weeks: 1 to 16, week 9 = launch week.

    Understands: 'before launch', 'since launch' / 'after launch', 'week 12', 'weeks 9 to 12', 'weeks 9-12',
    and weeks in a row written as a list ('weeks 9 and 10', 'week 9, 10 and 11').
    No week named means all 16 weeks. A week outside 1 to 16 gives None.
    Weeks named one by one that are not in a row ('weeks 9 and 12') give NOT_IN_A_ROW: the chat does not guess.
    """
    q = question.lower()
    if "before launch" in q or "pre-launch" in q:
        return (1, 8)
    if "since launch" in q or "after launch" in q or "post-launch" in q:
        return (9, 16)
    listed = re.search(r"weeks?\s*(\d+(?:\s*(?:,|and|&)\s*(?:weeks?\s*)?\d+)+)", q)
    if listed:
        numbers = sorted(int(n) for n in re.findall(r"\d+", listed.group(1)))
        if numbers[0] < 1 or numbers[-1] > 16:
            return None
        if numbers == list(range(numbers[0], numbers[-1] + 1)):
            return (numbers[0], numbers[-1])
        return NOT_IN_A_ROW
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
    q = question.lower().replace("-", " ").replace("_", " ")     # 'free-delivery' and 'free_delivery' read as 'free delivery'
    found = []
    for word, group in GROUP_WORDS.items():
        if word in q and group not in found:
            found.append(group)
    return found


PLACE_OK = {"the", "all", "total", "week", "weeks", "launch", "each", "every", "both", "free", "control",
            "overall", "general", "daytime", "day", "customers", "users", "orders"}


def find_unknown_place(question, all_cities):
    """A place the chat does not have: a real city that is not in the data, or an unknown word after 'in', 'at', 'for' or 'from'."""
    q = question.lower()
    known = {c.lower() for c in all_cities} | set(CITY_ALIASES) | set(BAND_WORDS) | PLACE_OK
    for place in OTHER_PLACES:                                  # a real place that is not in the data, however it is worded
        if re.search(rf"\b{place}\b", q):
            return place
    for word in re.findall(r"\b(?:in|at|for|from)\s+([a-z]+)", q):
        if word not in known:
            return word
    return None


NOT_SUPPORTED = ["per day", "each day", "by day", "daily", "per week", "by week", "weekly", "per city", "by city",
                 "each city", "per store", "by store", "each store", "which city", "which store", "best", "worst",
                 "highest", "lowest", "compare", " vs ", "versus",
                 "per user", "per customer", "per buyer", "each user", "each customer", "per hour", "by hour"]


def find_unsupported(question):
    """A breakdown, ranking or comparison. The chat gives one number for one selection."""
    q = f" {question.lower()} "
    for phrase in NOT_SUPPORTED:
        if phrase in q:
            return phrase.strip()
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
    if weeks == NOT_IN_A_ROW:
        return {"ok": False, "message": "I can read weeks that follow each other, like 'weeks 9 to 12', "
                "but not separate weeks. Ask for one block of weeks."}
    unsupported = find_unsupported(question)
    if unsupported:
        return {"ok": False, "message": f"I give one number for one selection, so I cannot do '{unsupported}'. "
                "The Drill-down tab shows breakdowns by city, store and day, and the Experiment tab compares the groups."}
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