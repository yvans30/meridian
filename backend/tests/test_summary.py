from datetime import date
from decimal import Decimal

import pytest

from meridian.timeline.service import NoPrices
from meridian.timeline.summary import build_summary

TODAY = date(2025, 12, 16)


def rounded(*values):
    return [None if value is None else round(value, 2) for value in values]


def test_returns_compare_the_end_of_the_range_with_the_close_before_it(conn, market):
    summary = build_summary(conn, "zza", date(2025, 11, 1), date(2025, 11, 30), TODAY)
    assert rounded(summary.price_return, summary.benchmark_return, summary.spread) == [20, 2, 18]
    assert (summary.ticker, summary.partial) == ("ZZA", False)


def test_macro_goes_from_before_the_range_to_its_end(conn, market):
    macro = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 11, 30), TODAY).macro
    assert [(m.key, *rounded(m.before, m.after)) for m in macro] == [
        ("fed_funds", Decimal("4.09"), Decimal("3.88")), ("us10y", Decimal("4.10"), Decimal("4.02")),
        ("inflation", 2, 3), ("unemployment", Decimal("4.4"), None)]


def test_a_series_that_stops_early_is_reported(conn, market):
    warnings = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 11, 30), TODAY).warnings
    assert warnings == ("US_UNEMPLOYMENT stops at 2025-09-30: run python -m meridian.ingest US_UNEMPLOYMENT",)


def test_a_range_ending_mid_month_does_not_report_a_series_up_to_date(conn, market):
    warnings = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 11, 14), TODAY).warnings
    assert not any("US_FED_FUNDS" in warning for warning in warnings)


def test_a_range_from_the_first_session_has_no_return(conn, market):
    summary = build_summary(conn, "ZZA", date(2025, 10, 1), date(2025, 11, 30), TODAY)
    assert (summary.price_return, summary.benchmark_return, summary.spread, summary.partial) == (None, None, None, True)


@pytest.mark.parametrize("ticker, start, end, message", [
    ("NOPE", date(2025, 11, 1), date(2025, 11, 30), "market add NOPE"),
    ("ZZA", date(2025, 11, 29), date(2025, 11, 29), "between 2025-11-29 and 2025-11-29")])
def test_a_range_without_sessions_is_an_error(conn, zza, ticker, start, end, message):
    with pytest.raises(NoPrices, match=message):
        build_summary(conn, ticker, start, end, TODAY)


def test_a_daily_series_is_expected_up_to_the_end_of_the_range(conn, market):
    warnings = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 12, 12), TODAY).warnings
    assert any(warning.startswith("US10Y stops at 2025-11-28") for warning in warnings)


def test_a_range_still_running_reports_series_that_stopped_long_ago(conn, market):
    warnings = build_summary(conn, "ZZA", date(2025, 11, 1), date(2026, 12, 31), date(2026, 12, 16)).warnings
    assert {warning.split()[0] for warning in warnings if " stops at " in warning} == {
        "US_FED_FUNDS", "US10Y", "US_CPI_NSA", "US_UNEMPLOYMENT"}


def test_a_range_still_running_does_not_expect_the_current_month(conn, market):
    warnings = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 12, 31), date(2025, 12, 1)).warnings
    assert not any("US_FED_FUNDS" in warning for warning in warnings)


def test_the_twelve_month_figures_go_from_before_the_range_to_its_end(conn, facts):
    rows = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 11, 30), TODAY).fundamentals
    assert [(row.key, *rounded(row.before, row.after)) for row in rows] == [
        ("revenue_ttm", None, 400), ("net_income_ttm", None, None), ("operating_margin_ttm", None, 25),
        ("free_cash_flow_ttm", None, None)]
    assert rows[0].label == "Revenu, 12 mois" and rows[0].unit == "usd_total"


def test_the_filings_of_the_range_give_the_quarter_and_its_change(conn, facts):
    filings = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 11, 30), TODAY).filings
    assert [(f.label, f.published_at) for f in filings] == [("T4 2025", date(2025, 11, 5))]
    assert [(m.key, *rounded(m.value, m.change)) for m in filings[0].metrics] == [
        ("revenue", 130, None), ("net_income", None, None), ("eps_diluted", None, None)]


def test_a_range_without_filing_lists_none_and_keeps_the_known_figures(conn, facts):
    summary = build_summary(conn, "ZZA", date(2025, 11, 10), date(2025, 11, 30), TODAY)
    assert summary.filings == ()
    assert rounded(summary.fundamentals[0].before, summary.fundamentals[0].after) == [400, 400]


def test_an_asset_without_fundamentals_has_no_fundamental_block(conn, market):
    summary = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 11, 30), TODAY)
    assert (summary.fundamentals, summary.filings) == ((), ())


def test_the_filings_follow_the_language(conn, facts):
    summary = build_summary(conn, "ZZA", date(2025, 11, 1), date(2025, 11, 30), TODAY, "en")
    assert summary.filings[0].label == "Q4 2025"
    assert summary.filings[0].metrics[0].label == "Revenue"
    assert summary.fundamentals[2].label == "Operating margin, 12 months"
