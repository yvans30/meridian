from datetime import date

import pytest
from helpers import add_split, add_stock

from meridian.timeline.service import NoPrices, build_matrix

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
