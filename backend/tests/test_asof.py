from datetime import date, datetime, timezone
from decimal import Decimal

from helpers import add_observation
from meridian.domain.models import AsOfQuery
from meridian.repositories.postgres import PostgresObservationRepository

UTC = timezone.utc
Q1 = (date(2024, 1, 1), date(2024, 3, 31))
Q2 = (date(2024, 4, 1), date(2024, 6, 30))


def at(month, day, hour=0):
    return datetime(2024, month, day, hour, tzinfo=UTC)


def as_of(conn, when, mode="strict", metric_code="TEST_METRIC"):
    query = AsOfQuery(ticker="TST", metric_code=metric_code, as_of=when, mode=mode)
    return PostgresObservationRepository(conn).as_of(query)


def revised_quarter(conn, ref):
    vintages = [(Decimal("100"), at(4, 25), "source"), (Decimal("110"), at(5, 30), "source")]
    return add_observation(conn, ref, *Q1, vintages)


def test_strict_returns_nothing_before_the_first_publication(conn, ref):
    revised_quarter(conn, ref)
    assert as_of(conn, at(4, 24)) == []


def test_strict_returns_the_vintage_known_at_that_date(conn, ref):
    revised_quarter(conn, ref)
    first = as_of(conn, at(5, 1))
    assert [(v.value, v.revision_number, v.date_approximate) for v in first] == [(Decimal("100"), 0, False)]
    assert [v.value for v in as_of(conn, at(6, 15))] == [Decimal("110")]


def test_a_publication_exactly_at_the_requested_date_is_known(conn, ref):
    revised_quarter(conn, ref)
    assert [v.value for v in as_of(conn, at(5, 30))] == [Decimal("110")]


def test_strict_ignores_a_collected_date_that_is_after_the_request(conn, ref):
    revised_quarter(conn, ref)
    add_observation(conn, ref, *Q2, [(Decimal("7"), at(9, 1), "collected")])
    assert [v.period_end for v in as_of(conn, at(6, 30))] == [Q1[1]]


def test_soft_accepts_it_and_flags_the_date_as_approximate(conn, ref):
    revised_quarter(conn, ref)
    add_observation(conn, ref, *Q2, [(Decimal("7"), at(9, 1), "collected")])
    values = as_of(conn, at(6, 30), mode="soft")
    assert [(v.period_end, v.date_approximate) for v in values] == [(Q1[1], False), (Q2[1], True)]


def test_prices_are_not_known_before_their_session_ends(conn, ref):
    for day in (12, 13, 14):
        conn.execute("insert into prices (asset_id, trade_date, source_id, close) values (%s, %s, %s, %s)",
                     [ref.asset, date(2024, 3, day), ref.source, Decimal(day)])
    values = as_of(conn, at(3, 14, 12), metric_code="PRICE_CLOSE")
    assert [v.period_end.day for v in values] == [12, 13]


def test_soft_does_not_look_ahead_when_a_collected_vintage_is_known_at_the_date(conn, ref):
    add_observation(conn, ref, *Q1, [(Decimal("100"), at(1, 1), "collected"), (Decimal("105"), at(3, 1), "collected")])
    assert [(v.value, v.date_approximate) for v in as_of(conn, at(2, 1), mode="soft")] == [(Decimal("100"), True)]
    assert [v.value for v in as_of(conn, at(2, 1))] == [Decimal("100")]


def test_soft_never_returns_a_source_vintage_published_after_the_date(conn, ref):
    add_observation(conn, ref, *Q1, [(Decimal("100"), at(1, 1), "source"), (Decimal("105"), at(3, 1), "collected")])
    assert [(v.value, v.date_approximate) for v in as_of(conn, at(2, 1), mode="soft")] == [(Decimal("100"), False)]


def test_soft_falls_back_to_the_earliest_collected_vintage_when_none_is_known(conn, ref):
    add_observation(conn, ref, *Q2, [(Decimal("7"), at(9, 1), "collected"), (Decimal("9"), at(10, 1), "collected")])
    assert [(v.value, v.date_approximate) for v in as_of(conn, at(6, 30), mode="soft")] == [(Decimal("7"), True)]
    assert as_of(conn, at(6, 30)) == []
