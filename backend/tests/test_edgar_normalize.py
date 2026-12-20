import json
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

from meridian.providers.edgar import normalize

FIXTURES = Path(__file__).parent / "fixtures"
NFLX = json.loads((FIXTURES / "edgar_nflx.json").read_text())
AAPL = json.loads((FIXTURES / "edgar_aapl.json").read_text())


def find(result, metric, start, end):
    return [r for r in result.records if (r.metric_code, r.period_start, r.period_end) == (metric, start, end)]


def facts(concept, unit, *entries):
    return {"facts": {"us-gaap": {concept: {"units": {unit: [
        {"start": s, "end": e, "val": v, "filed": f, "form": form} for s, e, v, f, form in entries]}}}}}


def test_a_comparative_filed_a_year_later_is_dropped():
    found = find(normalize("NFLX", NFLX), "REVENUE", date(2025, 1, 1), date(2025, 3, 31))
    assert len(found) == 1
    assert found[0].value == Decimal("10542801000")
    assert found[0].published_at == datetime(2025, 4, 18, tzinfo=UTC)


def test_the_first_published_per_share_value_is_kept_before_the_split_adjustment():
    found = find(normalize("NFLX", NFLX), "EPS_DILUTED", date(2025, 1, 1), date(2025, 3, 31))
    assert [(r.value, r.published_at) for r in found] == [(Decimal("6.61"), datetime(2025, 4, 18, tzinfo=UTC))]


def test_the_year_is_kept_and_the_fourth_quarter_does_not_exist_alone():
    result = normalize("NFLX", NFLX)
    year = find(result, "REVENUE", date(2025, 1, 1), date(2025, 12, 31))
    assert [r.published_at for r in year] == [datetime(2026, 1, 23, tzinfo=UTC)]
    assert find(result, "REVENUE", date(2025, 10, 1), date(2025, 12, 31)) == []


def test_apple_keeps_the_earliest_filing_even_under_the_old_concept_name():
    found = find(normalize("AAPL", AAPL), "REVENUE", date(2017, 10, 1), date(2017, 12, 30))
    assert [(r.value, r.published_at) for r in found] == [(Decimal("88293000000"), datetime(2018, 2, 2, tzinfo=UTC))]


def test_a_53_week_year_is_kept():
    assert len(find(normalize("AAPL", AAPL), "REVENUE", date(2016, 9, 25), date(2017, 9, 30))) == 1


def test_a_metric_without_any_fact_is_reported_missing():
    data = facts("Revenues", "USD", ("2025-01-01", "2025-03-31", 5, "2025-04-18", "10-Q"))
    result = normalize("XOM", data)
    assert "OPERATING_INCOME" in result.missing and "REVENUE" not in result.missing


def test_other_forms_and_odd_durations_are_ignored():
    data = facts("Revenues", "USD", ("2025-01-01", "2025-03-31", 5, "2025-04-18", "8-K"),
                 ("2025-03-01", "2025-03-31", 6, "2025-04-18", "10-Q"),
                 ("2025-01-01", "2025-03-31", 7, "2025-04-18", "10-Q"))
    assert [r.value for r in normalize("T", data).records] == [Decimal("7")]


def test_two_concepts_filed_the_same_day_are_settled_by_the_list_order():
    data = {"facts": {"us-gaap": {
        "SalesRevenueNet": {"units": {"USD": [{"start": "2025-01-01", "end": "2025-03-31", "val": 1,
                                               "filed": "2025-04-18", "form": "10-Q"}]}},
        "Revenues": {"units": {"USD": [{"start": "2025-01-01", "end": "2025-03-31", "val": 2,
                                        "filed": "2025-04-18", "form": "10-Q"}]}}}}}
    assert [r.value for r in normalize("T", data).records] == [Decimal("2")]


def test_there_is_no_duplicate_period_per_metric():
    for data in (NFLX, AAPL):
        keys = [(r.metric_code, r.period_start, r.period_end) for r in normalize("T", data).records]
        assert len(keys) == len(set(keys))


def test_a_sixteen_week_quarter_is_kept():
    data = facts("Revenues", "USD", ("2025-02-02", "2025-05-24", 7, "2025-06-20", "10-Q"))
    assert [r.value for r in normalize("T", data).records] == [Decimal("7")]
