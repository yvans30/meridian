from datetime import date
from decimal import Decimal

import pytest

from meridian.timeline.service import build_matrix

TODAY = date(2025, 12, 16)
BEFORE, AFTER = 0, 1


def matrix(conn, **options):
    return build_matrix(conn, "ZZA", "month", 12, None, TODAY, with_fundamentals=True, **options)


def row(built, key):
    return next(r for r in built.rows if r.key == key)


def test_the_column_before_the_filing_shows_the_previous_quarter_as_carried(conn, facts):
    revenue = row(matrix(conn), "revenue")
    assert revenue.values[BEFORE] == 100
    assert (revenue.marks[BEFORE].label, revenue.marks[BEFORE].is_new) == ("T3 2025", False)


def test_the_column_containing_the_filing_shows_the_new_quarter_marked_new(conn, facts):
    revenue = row(matrix(conn), "revenue")
    assert revenue.values[AFTER] == 130
    assert (revenue.marks[AFTER].label, revenue.marks[AFTER].is_new) == ("T4 2025", True)
    assert revenue.marks[AFTER].published_at == date(2025, 11, 5)


def test_per_share_earnings_keep_the_third_quarter_and_follow_the_split_of_17_november(conn, facts):
    eps = row(matrix(conn), "eps_diluted")
    assert (eps.values[AFTER], eps.marks[AFTER].label, eps.marks[AFTER].is_new) == (Decimal("0.3"), "T3 2025", False)
    assert row(matrix(conn), "eps_diluted_ttm").values[AFTER] == Decimal("1.2")


def test_free_cash_flow_is_operating_cash_minus_capex(conn, facts):
    assert row(matrix(conn), "free_cash_flow").values[AFTER] == 150


def test_the_operating_margin_is_a_percentage_of_the_ttm_values(conn, facts):
    assert row(matrix(conn), "operating_margin_ttm").values[AFTER] == 25
    assert row(matrix(conn), "operating_margin_ttm").values[BEFORE] is None


def test_the_twenty_two_rows_come_after_the_eight_existing_ones(conn, facts):
    keys = [r.key for r in matrix(conn).rows]
    assert keys[:8] == ["close", "return", "spread", "volume", "fed_funds", "us10y", "inflation", "unemployment"]
    assert len(keys) == 30 and keys[-1] == "operating_margin_ttm"


def test_an_asset_without_facts_has_no_fundamental_rows(conn, market):
    assert [r.key for r in matrix(conn).rows][-1] == "unemployment"


def test_fundamentals_are_off_unless_asked(conn, facts):
    assert len(build_matrix(conn, "ZZA", "month", 12, None, TODAY).rows) == 8
