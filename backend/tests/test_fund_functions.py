from datetime import date
from decimal import Decimal

import pytest
from helpers import add_company, add_fact, add_split

TODAY = date(2026, 12, 20)


def quarters(conn, asset, code, as_of, today=TODAY):
    return conn.execute("select * from fund_quarters(%s, %s, %s, %s) order by period_end",
                        [asset, code, as_of, today]).fetchall()


@pytest.fixture
def co(conn):
    return add_company(conn, "FCO")


def test_a_published_quarter_is_returned_with_its_filing_date(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-03-31", 100, "2025-04-18")
    assert quarters(conn, co, "REVENUE", date(2025, 12, 31)) == [(date(2025, 3, 31), 100, date(2025, 4, 18))]


def test_the_fourth_quarter_is_the_year_minus_nine_months_dated_at_the_annual_filing(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-09-30", 33132274000, "2025-10-22")
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-12-31", 45183036000, "2026-01-23")
    assert quarters(conn, co, "REVENUE", date(2026, 3, 1)) == [(date(2025, 12, 31), 12050762000, date(2026, 1, 23))]


def test_a_second_quarter_is_derived_only_without_a_direct_fact(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-03-31", 100, "2025-04-18")
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-06-30", 250, "2025-07-18")
    assert quarters(conn, co, "REVENUE", date(2025, 12, 31))[-1] == (date(2025, 6, 30), 150, date(2025, 7, 18))
    add_fact(conn, "FCO", "REVENUE", "2025-04-01", "2025-06-30", 140, "2025-07-18")
    second = [row for row in quarters(conn, co, "REVENUE", date(2025, 12, 31)) if row[0] == date(2025, 6, 30)]
    assert second == [(date(2025, 6, 30), 140, date(2025, 7, 18))]


def test_a_fact_published_after_the_date_is_not_known_yet(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-09-30", 300, "2025-10-22")
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-12-31", 420, "2026-01-23")
    assert quarters(conn, co, "REVENUE", date(2026, 1, 22)) == []
    assert len(quarters(conn, co, "REVENUE", date(2026, 1, 23))) == 1


def test_per_share_earnings_have_no_derived_quarter(conn, co):
    add_fact(conn, "FCO", "EPS_DILUTED", "2025-01-01", "2025-09-30", 3, "2025-10-22")
    add_fact(conn, "FCO", "EPS_DILUTED", "2025-01-01", "2025-12-31", 4, "2026-01-23")
    assert quarters(conn, co, "EPS_DILUTED", date(2026, 3, 1)) == []


def test_a_split_before_the_filing_is_already_in_the_published_value(conn, co):
    add_fact(conn, "FCO", "EPS_DILUTED", "2025-07-01", "2025-09-30", Decimal("6.00"), "2025-10-22")
    add_split(conn, co, "2025-10-10", 10)
    assert quarters(conn, co, "EPS_DILUTED", date(2026, 3, 1))[0][1] == Decimal("6.00")


def test_a_split_after_the_filing_divides_the_published_value(conn, co):
    add_fact(conn, "FCO", "EPS_DILUTED", "2025-01-01", "2025-03-31", Decimal("6.61"), "2025-04-18")
    add_split(conn, co, "2025-11-17", 10)
    assert quarters(conn, co, "EPS_DILUTED", date(2026, 3, 1))[0][1] == Decimal("0.661")


def test_consecutive_splits_compose_and_a_reverse_split_multiplies(conn, co):
    add_fact(conn, "FCO", "EPS_DILUTED", "2025-01-01", "2025-03-31", 8, "2025-04-18")
    add_split(conn, co, "2025-06-01", 2)
    add_split(conn, co, "2025-09-01", 10)
    assert quarters(conn, co, "EPS_DILUTED", date(2026, 3, 1))[0][1] == Decimal("0.4")
    other = add_company(conn, "FCR")
    add_fact(conn, "FCR", "EPS_DILUTED", "2025-01-01", "2025-03-31", Decimal("0.5"), "2025-04-18")
    add_split(conn, other, "2025-06-01", Decimal("0.1"))
    assert quarters(conn, other, "EPS_DILUTED", date(2026, 3, 1))[0][1] == Decimal("5")


def test_a_split_in_the_future_is_ignored(conn, co):
    add_fact(conn, "FCO", "EPS_DILUTED", "2025-01-01", "2025-03-31", 8, "2025-04-18")
    add_split(conn, co, "2027-01-04", 4)
    assert quarters(conn, co, "EPS_DILUTED", date(2026, 3, 1))[0][1] == Decimal("8")


@pytest.mark.parametrize("period_end, year_end, label", [
    ("2025-12-31", "1231", "T4 2025"), ("2025-12-27", "0927", "T1 2026"), ("2025-09-27", "0927", "T4 2025"),
    ("2026-03-28", "0927", "T2 2026"), ("2025-03-31", "1231", "T1 2025"),
])
def test_the_fiscal_label_follows_the_fiscal_year_end(conn, period_end, year_end, label):
    assert conn.execute("select fiscal_label(%s, %s)", [period_end, year_end]).fetchone()[0] == label
