from decimal import Decimal

import pytest
from helpers import add_split, add_stock

from meridian.sql_loader import load_sql

ZZA = {"2025-10-30": ("990", "100"), "2025-10-31": ("1000", "100"), "2025-11-14": ("1100", "200"),
       "2025-11-17": ("121", "3000"), "2025-11-28": ("120", "1000")}


@pytest.fixture
def zza(conn):
    asset_id = add_stock(conn, "ZZA", ZZA)
    add_split(conn, asset_id, "2025-11-17", 10)
    return asset_id


def row(conn, name, asset_id, benchmark_id=None, granularity="month", today="2025-12-16"):
    params = {"asset_id": asset_id, "benchmark_id": benchmark_id, "granularity": granularity, "count": 12,
              "until": None, "today": today}
    values = [value for _, value in conn.execute(load_sql(f"matrix/{name}"), params).fetchall()]
    return [None if value is None else round(value, 2) for value in values]


def test_close_is_the_last_adjusted_close(conn, zza):
    assert row(conn, "close", zza) == [100, 120]


def test_a_split_is_not_a_fall(conn, zza):
    assert row(conn, "return", zza) == [None, Decimal("20.00")]


def test_volume_is_summed_in_new_shares(conn, zza):
    assert row(conn, "volume", zza) == [2000, 6000]


def test_spread_is_in_points_between_the_same_sessions(conn, zza):
    spy = add_stock(conn, "SPY", {"2025-10-31": ("500", "1"), "2025-11-28": ("510", "1")})
    assert row(conn, "spread", zza, spy) == [None, Decimal("18.00")]


def test_spread_is_empty_when_the_benchmark_lacks_a_session(conn, zza):
    spy = add_stock(conn, "SPY", {"2025-10-31": ("500", "1"), "2025-11-26": ("510", "1")})
    assert row(conn, "spread", zza, spy) == [None, None]


def test_spread_is_empty_without_benchmark(conn, zza):
    assert row(conn, "spread", zza) == [None, None]
