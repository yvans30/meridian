from decimal import Decimal

import pytest
from helpers import add_split, add_stock, add_values

ZZA = {"2025-10-30": ("990", "100"), "2025-10-31": ("1000", "100"), "2025-11-14": ("1100", "200"),
       "2025-11-17": ("121", "3000"), "2025-11-28": ("120", "1000")}


@pytest.fixture
def zza(conn):
    asset_id = add_stock(conn, "ZZA", ZZA)
    add_split(conn, asset_id, "2025-11-17", 10)
    return asset_id


def closes(conn, asset_id, today):
    return conn.execute("select close, volume from adjusted_prices(%s) where asset_id = %s order by trade_date",
                        [today, asset_id]).fetchall()


def periods(conn, asset_id, granularity, count=12, until=None, today="2025-12-16"):
    return conn.execute("select period_start::text, period_end::text, partial from matrix_periods(%s, %s, %s, %s, %s)",
                        [asset_id, granularity, count, until, today]).fetchall()


def test_prices_before_an_executed_split_are_adjusted(conn, zza):
    assert closes(conn, zza, "2025-12-16") == [(99, 1000), (100, 1000), (110, 2000), (121, 3000), (120, 1000)]


def test_a_split_after_today_is_ignored(conn, zza):
    assert closes(conn, zza, "2025-11-14")[2] == (1100, 200)


def test_two_splits_multiply(conn, zza):
    add_split(conn, zza, "2025-11-28", 2)
    assert closes(conn, zza, "2025-12-16")[0] == (Decimal("49.5"), 2000)


def test_the_first_month_is_partial_and_a_finished_month_is_not(conn, zza):
    assert periods(conn, zza, "month") == [("2025-10-01", "2025-10-31", True), ("2025-11-01", "2025-11-30", False)]


def test_a_month_not_over_is_partial(conn, zza):
    assert periods(conn, zza, "month", today="2025-11-28")[-1][2] is True


def test_a_finished_month_without_its_last_sessions_is_partial(conn):
    asset_id = add_stock(conn, "ZZB", {"2025-10-31": ("10", "1"), "2025-11-20": ("11", "1")})
    assert periods(conn, asset_id, "month")[-1][2] is True


def test_a_week_and_a_quarter_span_their_calendar_bounds(conn):
    asset_id = add_stock(conn, "ZZC", {"2025-12-29": ("1", "1"), "2026-01-02": ("1", "1")})
    assert [p[:2] for p in periods(conn, asset_id, "week", today="2026-02-01")] == [("2025-12-29", "2026-01-04")]
    assert periods(conn, asset_id, "quarter", today="2026-02-01")[0][:2] == ("2025-10-01", "2025-12-31")


def test_count_and_until_choose_the_columns(conn, zza):
    assert [p[0] for p in periods(conn, zza, "day", count=2)] == ["2025-11-17", "2025-11-28"]
    assert [p[0] for p in periods(conn, zza, "month", count=1, until="2025-10-31")] == ["2025-10-01"]


def test_the_latest_vintage_wins(conn):
    add_values(conn, "US_CPI_NSA", "CPI", "2025-11-01", "2025-11-30", ["308", "309"])
    assert conn.execute("select value from latest_values() v join assets a on a.id = v.asset_id "
                        "where a.ticker = 'US_CPI_NSA'").fetchall() == [(309,)]


def test_a_range_is_partial_by_the_same_rule_as_a_column(conn, zza):
    def partial(start, end):
        return conn.execute("select period_is_partial(%s, %s, %s, %s)", [zza, start, end, "2025-12-16"]).fetchone()[0]

    assert partial("2025-11-01", "2025-11-30") is False
    assert partial("2025-10-01", "2025-11-30") is True  # holds the first session
    assert partial("2025-12-01", "2025-12-31") is True  # not over
