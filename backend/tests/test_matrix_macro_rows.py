from decimal import Decimal

import pytest
from helpers import add_stock, add_values

from meridian.sql_loader import load_sql

SESSIONS = ["2025-09-30", "2025-10-31", "2025-11-28", "2025-12-15"]


@pytest.fixture
def asset(conn):
    return add_stock(conn, "ZZM", {day: ("1", "1") for day in SESSIONS})


def row(conn, name, asset_id, granularity="month"):
    params = {"asset_id": asset_id, "benchmark_id": None, "granularity": granularity, "count": 12, "until": None,
              "today": "2025-12-16"}
    values = [value for _, value in conn.execute(load_sql(f"matrix/{name}"), params).fetchall()]
    return [None if value is None else round(value, 2) for value in values]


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
    assert row(conn, "inflation", asset) == [None, None, Decimal("3.00"), Decimal("2.00")]
    assert row(conn, "inflation", asset, "quarter") == [None, Decimal("2.00")]


def test_unemployment_is_the_last_known_month(conn, asset):
    add_values(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-10-01", "2025-10-31", ["4.4"])
    add_values(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-11-01", "2025-11-30", ["4.6"])
    assert row(conn, "unemployment", asset, "quarter") == [None, Decimal("4.60")]


@pytest.mark.parametrize("name", ["fed_funds", "inflation", "unemployment"])
@pytest.mark.parametrize("granularity", ["day", "week"])
def test_monthly_rows_are_empty_below_the_month(conn, asset, name, granularity):
    add_values(conn, "US_FED_FUNDS", "FED_FUNDS", "2025-11-01", "2025-11-30", ["4.00"])
    add_values(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-11-01", "2025-11-30", ["4.6"])
    for start, end, value in [("2024-11-01", "2024-11-30", "300"), ("2025-11-01", "2025-11-30", "309")]:
        add_values(conn, "US_CPI_NSA", "CPI", start, end, [value])
    assert set(row(conn, name, asset, granularity)) == {None}
