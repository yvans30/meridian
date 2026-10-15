from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from meridian.domain.models import AsOfQuery, FetchRequest, NormalizedRecord

UTC = timezone.utc


def record(**overrides):
    fields = dict(asset_ticker="US_GDP", metric_code="GDP", period_start=date(2024, 1, 1),
                  period_end=date(2024, 3, 31), value="22000.123456789123", published_at=None)
    return NormalizedRecord(**{**fields, **overrides})


def test_value_keeps_every_digit_as_a_decimal():
    assert record().value == Decimal("22000.123456789123")


def test_naive_published_at_is_rejected():
    with pytest.raises(ValidationError):
        record(published_at=datetime(2024, 4, 25))


def test_aware_published_at_is_accepted():
    assert record(published_at=datetime(2024, 4, 25, tzinfo=UTC)).published_at.tzinfo is not None


def test_period_start_after_period_end_is_rejected():
    with pytest.raises(ValidationError):
        record(period_start=date(2024, 4, 1))


def test_stock_record_may_have_no_period_start():
    assert record(period_start=None).period_start is None


def test_records_are_immutable():
    with pytest.raises(ValidationError):
        record().value = Decimal("1")


def test_as_of_query_rejects_naive_datetime():
    with pytest.raises(ValidationError):
        AsOfQuery(ticker="US_GDP", metric_code="GDP", as_of=datetime(2024, 5, 1))


def test_as_of_query_defaults_to_strict_and_unknown_mode_is_rejected():
    query = AsOfQuery(ticker="US_GDP", metric_code="GDP", as_of=datetime(2024, 5, 1, tzinfo=UTC))
    assert query.mode == "strict"
    with pytest.raises(ValidationError):
        AsOfQuery(ticker="US_GDP", metric_code="GDP", as_of=datetime(2024, 5, 1, tzinfo=UTC), mode="lax")


def test_fetch_request_dates_are_optional():
    assert FetchRequest(ticker="US_GDP").start is None


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_non_finite_values_are_rejected(value):
    with pytest.raises(ValidationError):
        record(value=Decimal(value))
    with pytest.raises(ValidationError):
        record(value=value)
