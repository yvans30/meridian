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


def ttm(conn, asset, as_of, code="REVENUE"):
    return conn.execute("select * from fund_ttm(%s, %s, %s, %s)", [asset, code, as_of, TODAY]).fetchall()


def yoy(conn, asset, as_of, code="REVENUE"):
    return conn.execute("select * from fund_yoy(%s, %s, %s, %s)", [asset, code, as_of, TODAY]).fetchall()


def test_the_ttm_is_the_last_year_plus_the_current_cumulative_minus_the_same_cumulative_a_year_ago(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2024-01-01", "2024-12-31", 400, "2025-01-23")
    add_fact(conn, "FCO", "REVENUE", "2024-01-01", "2024-09-30", 290, "2024-10-22")
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-09-30", 330, "2025-10-22")
    assert ttm(conn, co, date(2025, 11, 30)) == [(date(2025, 9, 30), 440, date(2025, 10, 22))]


def test_right_after_the_annual_report_the_ttm_is_the_year(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-12-31", 460, "2026-01-23")
    assert ttm(conn, co, date(2026, 2, 1)) == [(date(2025, 12, 31), 460, date(2026, 1, 23))]


def test_without_the_cumulative_of_the_year_before_there_is_no_ttm(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2024-01-01", "2024-12-31", 400, "2025-01-23")
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-09-30", 330, "2025-10-22")
    assert ttm(conn, co, date(2025, 11, 30)) == []


def test_a_53_week_year_and_shifted_period_ends_still_match(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2016-09-25", "2017-09-30", 1000, "2017-11-03")
    add_fact(conn, "FCO", "REVENUE", "2017-10-01", "2017-12-30", 300, "2018-02-02")
    add_fact(conn, "FCO", "REVENUE", "2016-09-25", "2016-12-31", 280, "2017-01-31")
    assert ttm(conn, co, date(2018, 3, 1)) == [(date(2017, 12, 30), 1020, date(2018, 2, 2))]


def test_the_year_over_year_change_is_a_percentage_of_the_same_quarter_a_year_before(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2024-01-01", "2024-03-31", 100, "2024-04-18")
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-03-31", 120, "2025-04-18")
    assert yoy(conn, co, date(2025, 6, 1)) == [(date(2025, 3, 31), 20, date(2025, 4, 18))]


def test_shifted_quarter_ends_are_compared(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2024-09-29", "2024-12-28", 100, "2025-01-31")
    add_fact(conn, "FCO", "REVENUE", "2025-09-28", "2025-12-27", 110, "2026-01-30")
    assert yoy(conn, co, date(2026, 3, 1))[0][1] == 10


@pytest.mark.parametrize("base", [0, -5])
def test_a_zero_or_negative_base_gives_no_year_over_year(conn, co, base):
    add_fact(conn, "FCO", "REVENUE", "2024-01-01", "2024-03-31", base, "2024-04-18")
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-03-31", 10, "2025-04-18")
    assert yoy(conn, co, date(2025, 6, 1)) == []


def test_a_sixteen_week_fourth_quarter_is_derived_from_the_36_week_cumulative(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2024-09-02", "2025-05-11", 600, "2025-06-20")
    add_fact(conn, "FCO", "REVENUE", "2024-09-02", "2025-08-31", 880, "2025-10-15")
    assert quarters(conn, co, "REVENUE", date(2025, 12, 1)) == [(date(2025, 8, 31), 280, date(2025, 10, 15))]


def test_a_sixteen_week_first_quarter_counts_as_a_quarter(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2025-02-02", "2025-05-24", 100, "2025-06-20")
    assert quarters(conn, co, "REVENUE", date(2025, 12, 1)) == [(date(2025, 5, 24), 100, date(2025, 6, 20))]


def test_the_fiscal_label_does_not_shift_a_year_when_the_year_ends_in_early_january(conn):
    for year_end in ("0103", "1228", "1231"):
        assert conn.execute("select fiscal_label('2025-09-27', %s)", [year_end]).fetchone()[0] == "T3 2025"


def test_a_stale_annual_is_not_a_ttm_when_newer_facts_exist(conn, co):
    add_fact(conn, "FCO", "REVENUE", "2022-01-01", "2022-12-31", 400, "2023-02-01")
    add_fact(conn, "FCO", "REVENUE", "2025-01-01", "2025-09-30", 330, "2025-10-22")
    assert ttm(conn, co, date(2025, 12, 1)) == []
