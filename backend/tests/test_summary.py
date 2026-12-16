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
