from datetime import date

import pytest
from helpers import add_split, add_stock, add_values

from meridian.timeline.service import ROWS, NoPrices, build_matrix

ZZA = {"2025-10-30": ("990", "100"), "2025-10-31": ("1000", "100"), "2025-11-14": ("1100", "200"),
       "2025-11-17": ("121", "3000"), "2025-11-28": ("120", "1000")}
TODAY = date(2025, 12, 16)


@pytest.fixture
def zza(conn):
    asset_id = add_stock(conn, "ZZA", ZZA)
    add_split(conn, asset_id, "2025-11-17", 10)
    return asset_id


def test_the_matrix_has_the_eight_rows_in_order(conn, zza):
    matrix = build_matrix(conn, "zza", "month", 12, None, TODAY)
    assert [r.key for r in matrix.rows] == ["close", "return", "spread", "volume", "fed_funds", "us10y", "inflation",
                                            "unemployment"]
    assert (matrix.ticker, len(matrix.periods)) == ("ZZA", 2)


def test_missing_benchmark_and_series_are_reported(conn, zza):
    warnings = " ".join(build_matrix(conn, "ZZA", "month", 12, None, TODAY).warnings)
    assert "market add SPY" in warnings and "meridian.ingest US_CPI_NSA" in warnings


def test_a_stale_benchmark_is_reported(conn, zza):
    add_stock(conn, "SPY", {"2025-10-31": ("500", "1")})
    assert any("market refresh" in w for w in build_matrix(conn, "ZZA", "month", 12, None, TODAY).warnings)


@pytest.mark.parametrize("ticker, until", [("NOPE", None), ("US_CPI", None), ("ZZA", date(2025, 1, 1))])
def test_nothing_to_show_is_an_error(conn, zza, ticker, until):
    with pytest.raises(NoPrices):
        build_matrix(conn, ticker, "month", 12, until, TODAY)


@pytest.mark.parametrize("granularity, last_month, stale", [
    ("quarter", ("2025-08-01", "2025-08-31"), True), ("quarter", ("2025-09-01", "2025-09-30"), False),
    ("day", ("2025-08-01", "2025-08-31"), False)])
def test_a_series_that_stops_before_a_finished_period_is_reported(conn, granularity, last_month, stale):
    add_stock(conn, "ZZM", {"2025-09-30": ("1", "1"), "2025-12-15": ("1", "1")})
    add_values(conn, "US_FED_FUNDS", "FED_FUNDS", *last_month, ["4.00"])
    warnings = build_matrix(conn, "ZZM", granularity, 12, None, TODAY).warnings
    assert any(w.startswith("US_FED_FUNDS stops at") for w in warnings) is stale


@pytest.mark.parametrize("last_day, stale", [("2025-11-28", False), ("2025-11-14", True)])
def test_a_daily_series_may_end_a_few_days_before_the_period(conn, last_day, stale):
    add_stock(conn, "ZZM", {"2025-11-28": ("1", "1"), "2025-12-15": ("1", "1")})
    add_values(conn, "US10Y", "US10Y", None, last_day, ["4.00"])
    warnings = build_matrix(conn, "ZZM", "month", 12, None, TODAY).warnings
    assert any(w.startswith("US10Y stops at") for w in warnings) is stale


def test_an_untracked_ticker_says_how_to_add_it(conn):
    with pytest.raises(NoPrices, match="run python -m meridian.market add NOPE"):
        build_matrix(conn, "nope", "month", 12, None, TODAY)


def test_each_row_has_its_unit(conn, zza):
    units = [row.unit for row in build_matrix(conn, "ZZA", "month", 12, None, TODAY).rows]
    assert units == ["usd", "percent", "points", "shares", "percent", "percent", "percent", "percent"]


def test_labels_carry_no_unit_and_every_row_is_described():
    for row in ROWS:
        assert not any(mark in row.label for mark in ("%", "(", "points"))
        assert len(row.description) > 20


def test_the_spread_is_described_against_spy():
    assert "SPY" in next(row for row in ROWS if row.key == "spread").description
