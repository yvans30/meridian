from datetime import date
from decimal import Decimal

import pytest
from helpers import add_stock, add_values, add_vintages

from meridian.sql_loader import load_sql
from meridian.timeline.service import build_matrix

SESSIONS = ["2025-09-30", "2025-10-31", "2025-11-28", "2025-12-15"]


@pytest.fixture
def asset(conn):
    return add_stock(conn, "ZZM", {day: ("1", "1") for day in SESSIONS})


def cells(conn, name, asset_id, granularity="month", today="2025-12-16"):
    params = {"asset_id": asset_id, "benchmark_id": None, "granularity": granularity, "count": 12, "until": None,
              "today": today}
    return conn.execute(load_sql(f"matrix/{name}"), params).fetchall()


def row(conn, name, asset_id, granularity="month"):
    return [None if value is None else round(value, 2) for _, value, *_ in cells(conn, name, asset_id, granularity)]


def test_fed_funds_is_the_average_of_the_months(conn, asset):
    for start, end, value in [("2025-07-01", "2025-07-31", "4.30"), ("2025-08-01", "2025-08-31", "4.20"),
                              ("2025-09-01", "2025-09-30", "4.00")]:
        add_values(conn, "US_FED_FUNDS", "FED_FUNDS", start, end, [value])
    assert row(conn, "fed_funds", asset, "quarter") == [Decimal("4.17"), None]


def test_ten_year_is_the_last_daily_value(conn, asset):
    add_values(conn, "US10Y", "US10Y", None, "2025-11-14", ["4.10"])
    add_values(conn, "US10Y", "US10Y", None, "2025-11-28", ["4.02"])
    assert row(conn, "us10y", asset) == [None, None, Decimal("4.02"), None]


def test_inflation_compares_the_same_month_and_leaves_a_gap_empty(conn, asset):
    for start, end, value in [("2024-10-01", "2024-10-31", "299"), ("2024-11-01", "2024-11-30", "300"),
                              ("2024-12-01", "2024-12-31", "301"), ("2025-11-01", "2025-11-30", "309"),
                              ("2025-12-01", "2025-12-31", "307.02")]:
        add_values(conn, "US_CPI_NSA", "CPI", start, end, [value])
    # December is published on the first days of January: not known yet on the 16th.
    assert row(conn, "inflation", asset) == [None, None, Decimal("3.00"), None]
    assert row(conn, "inflation", asset, "quarter") == [None, Decimal("3.00")]
    assert [value for _, value, *_ in cells(conn, "inflation", asset, today="2026-01-05")][3] == Decimal("2.00")


def test_unemployment_is_the_last_known_month(conn, asset):
    add_values(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-10-01", "2025-10-31", ["4.4"])
    add_values(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-11-01", "2025-11-30", ["4.6"])
    assert row(conn, "unemployment", asset, "quarter") == [None, Decimal("4.60")]


DAYS = ["2025-11-05", "2025-11-06", "2025-11-07", "2025-11-10", "2025-12-04", "2025-12-05", "2025-12-15"]


@pytest.fixture
def daily(conn):
    return add_stock(conn, "ZZD", {day: ("1", "1") for day in DAYS})


@pytest.fixture
def unemployment(conn):
    add_vintages(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-09-01", "2025-09-30", [("4.3", "2025-10-03")])
    add_vintages(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-10-01", "2025-10-31",
                 [("4.4", "2025-11-07"), ("4.5", "2025-12-05")])
    add_vintages(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-11-01", "2025-11-30", [("4.6", "2025-12-05")])


def by_day(conn, name, asset_id, granularity="day", today="2025-12-16"):
    return {str(start): (round(value, 2) if value is not None else None, label, published and str(published), new)
            for start, value, label, published, new in cells(conn, name, asset_id, granularity, today)}


def test_a_day_before_the_release_shows_the_previous_month_as_carried(conn, daily, unemployment):
    assert by_day(conn, "unemployment", daily)["2025-11-06"] == (Decimal("4.30"), "2025-09", "2025-10-03", False)


def test_the_release_day_shows_the_new_month_as_new(conn, daily, unemployment):
    assert by_day(conn, "unemployment", daily)["2025-11-07"] == (Decimal("4.40"), "2025-10", "2025-11-07", True)


def test_a_revision_published_later_leaves_earlier_columns_alone(conn, daily, unemployment):
    days = by_day(conn, "unemployment", daily)
    assert days["2025-12-04"] == (Decimal("4.40"), "2025-10", "2025-11-07", False)
    assert days["2025-12-05"] == (Decimal("4.60"), "2025-11", "2025-12-05", True)


def test_the_week_in_progress_stops_at_today(conn, daily, unemployment):
    weeks = by_day(conn, "unemployment", daily, "week", today="2025-12-04")
    assert weeks["2025-12-01"] == (Decimal("4.40"), "2025-10", "2025-11-07", False)
    assert weeks["2025-11-03"] == (Decimal("4.40"), "2025-10", "2025-11-07", True)


def test_daily_fed_funds_is_the_last_published_month(conn, daily):
    add_vintages(conn, "US_FED_FUNDS", "FED_FUNDS", "2025-10-01", "2025-10-31", [("4.09", "2025-11-03")])
    add_vintages(conn, "US_FED_FUNDS", "FED_FUNDS", "2025-11-01", "2025-11-30", [("3.88", "2025-12-01")])
    days = by_day(conn, "fed_funds", daily)
    assert days["2025-11-05"] == (Decimal("4.09"), "2025-10", "2025-11-03", False)
    assert days["2025-12-04"] == (Decimal("3.88"), "2025-11", "2025-12-01", False)


def test_daily_inflation_reads_both_months_as_known_that_day(conn, daily):
    add_vintages(conn, "US_CPI_NSA", "CPI", "2024-10-01", "2024-10-31", [("300", "2024-11-13"), ("303", "2025-12-05")])
    add_vintages(conn, "US_CPI_NSA", "CPI", "2025-10-01", "2025-10-31", [("309", "2025-11-07")])
    days = by_day(conn, "inflation", daily)
    assert days["2025-11-07"] == (Decimal("3.00"), "2025-10", "2025-11-07", True)
    assert days["2025-12-05"][0] == Decimal("1.98")


def test_daily_inflation_without_the_month_a_year_before_is_empty(conn, daily):
    add_vintages(conn, "US_CPI_NSA", "CPI", "2025-10-01", "2025-10-31", [("309", "2025-11-07")])
    assert by_day(conn, "inflation", daily)["2025-11-10"][0] is None


def test_monthly_columns_carry_no_mark(conn, asset, unemployment):
    assert {(label, published, new) for _, _, label, published, new in cells(conn, "unemployment", asset)} == {
        (None, None, None)}


def test_the_matrix_marks_daily_macro_cells_and_leaves_monthly_ones_unmarked(conn, daily, unemployment):
    today = date(2025, 12, 16)
    day = next(r for r in build_matrix(conn, "ZZD", "day", 12, None, today).rows if r.key == "unemployment")
    assert (day.marks[-1].label, day.marks[-1].is_new) == ("2025-11", False)
    month = next(r for r in build_matrix(conn, "ZZD", "month", 12, None, today).rows if r.key == "unemployment")
    assert month.marks == ()


def test_a_monthly_column_shows_the_version_known_on_the_day_the_view_is_set(conn, asset):
    add_vintages(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-10-01", "2025-10-31",
                 [("4.30", "2025-11-07"), ("4.40", "2025-12-05")])
    known = [value for _, value, *_ in cells(conn, "unemployment", asset, today="2025-11-20")]
    revised = [value for _, value, *_ in cells(conn, "unemployment", asset, today="2025-12-16")]
    assert (known[1], revised[1]) == (Decimal("4.30"), Decimal("4.40"))


def test_the_ten_year_yield_ignores_a_value_published_after_the_day(conn, asset):
    add_vintages(conn, "US10Y", "US10Y", None, "2025-11-14", [("4.10", "2025-11-17")])
    assert [value for _, value, *_ in cells(conn, "us10y", asset, today="2025-11-16")][2] is None
