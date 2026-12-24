"""Turns the four sidebar choices into the rows the dashboard calculates on."""


def apply_filters(orders, cities, bands, weeks, groups):
    """orders: one row per delivered order.
    cities, bands, groups: lists of the chosen values.
    weeks: a pair (first_week, last_week), both included.
    """
    keep = (
        orders["city"].isin(cities)
        & orders["hour_band"].isin(bands)
        & orders["week"].between(weeks[0], weeks[1])
        & orders["experiment_group"].isin(groups)
    )
    return orders[keep]