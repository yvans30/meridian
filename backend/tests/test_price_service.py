from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from meridian.domain.models import AssetInfo, CorporateAction, FetchRequest, PriceRecord
from meridian.prices.service import InvalidProviderData, PriceService, UnknownTicker
from meridian.providers.base import UnsupportedAsset
from meridian.providers.massive import MassiveError
from meridian.repositories.postgres import (
    PostgresAssetRepository, PostgresCorporateActionRepository, PostgresIngestionRunRepository, PostgresPriceRepository,
    PostgresSourceRepository,
)

NOW = datetime(2025, 11, 19, 15, tzinfo=UTC)
INFO = AssetInfo(ticker="ZZT", name="Test Co", asset_type="STOCK", country="USA", currency="USD")
LISTED = INFO.model_copy(update={"listed_on": date(2025, 11, 10)})


def bar(day, close="100"):
    return PriceRecord(trade_date=date(2025, 11, day), close=Decimal(close), volume=Decimal("10"))


def split(day):
    return CorporateAction(ex_date=date(2025, 11, day), action_type="split", ratio=Decimal("10"))


class FakeMarket:
    name = "massive"

    def __init__(self, bars=(), splits=(), info=INFO, error=None):
        self.bars, self.splits, self.info, self.error, self.calls = list(bars), list(splits), info, error, []

    def lookup(self, ticker):
        self.calls.append(ticker)
        return self.info

    def fetch_prices(self, request):
        self.calls.append(request)
        return iter(self.bars)

    def fetch_actions(self, ticker):
        if self.error:
            raise self.error
        return iter(self.splits)


def make_service(conn, market, now=NOW):
    return PriceService(
        PostgresAssetRepository(conn), PostgresSourceRepository(conn), PostgresPriceRepository(conn),
        PostgresCorporateActionRepository(conn), PostgresIngestionRunRepository(conn), market, market, market,
        conn.transaction, lambda: now)


def count(conn, table):
    return conn.execute(f"select count(*) from {table}").fetchone()[0]


def test_add_creates_the_asset_and_loads_complete_days_only(conn):
    market = FakeMarket([bar(18), bar(19)], [split(17)])
    result = make_service(conn, market).add("zzt")
    assert (result.ticker, result.prices_inserted, result.actions_inserted) == ("ZZT", 1, 1)
    assert (market.calls[1].start, market.calls[1].end) == (date(2023, 11, 19), date(2025, 11, 18))


def test_today_is_the_new_york_date(conn):
    market = FakeMarket([bar(18), bar(19)])
    result = make_service(conn, market, datetime(2025, 11, 19, 2, tzinfo=UTC)).add("ZZT")
    assert (market.calls[1].end, result.prices_inserted) == (date(2025, 11, 17), 0)
    assert "no prices returned" in result.warnings


@pytest.mark.parametrize("day", [date(2025, 11, 15), date(2025, 11, 16), date(2023, 11, 17)])
def test_a_weekend_or_too_old_bar_fails_the_stock_and_writes_nothing(conn, day):
    market = FakeMarket([bar(14), PriceRecord(trade_date=day, close=Decimal("100"))], [split(17)])
    with pytest.raises(InvalidProviderData, match=day.isoformat()):
        make_service(conn, market).add("ZZT")
    assert conn.execute("select count(*) from assets where ticker = 'ZZT'").fetchone()[0] == 0
    assert (count(conn, "prices"), count(conn, "corporate_actions")) == (0, 0)
    assert conn.execute("select status from ingestion_runs").fetchall() == [("failed",)]


def test_second_refresh_changes_nothing(conn):
    service = make_service(conn, FakeMarket([bar(14), bar(18)], [split(17)]))
    service.add("ZZT")
    [again] = service.refresh("ZZT")
    assert (again.prices_inserted, again.prices_updated, again.actions_inserted, again.actions_deleted) == (0, 0, 0, 0)
    assert count(conn, "price_revisions") == 0


def test_vanished_bar_is_kept_and_correction_is_audited(conn):
    make_service(conn, FakeMarket([bar(14), bar(18)])).add("ZZT")
    [result] = make_service(conn, FakeMarket([bar(18, "101")])).refresh("ZZT")
    assert (result.prices_updated, count(conn, "prices"), count(conn, "price_revisions")) == (1, 2, 1)


def test_moved_split_leaves_one_row(conn):
    make_service(conn, FakeMarket([bar(14)], [split(17)])).add("ZZT")
    [result] = make_service(conn, FakeMarket([bar(14)], [split(24)])).refresh("ZZT")
    assert (result.actions_inserted, result.actions_deleted) == (1, 1)
    assert (count(conn, "corporate_actions"), count(conn, "corporate_action_revisions")) == (1, 1)


def test_empty_answers_erase_nothing_and_warn(conn):
    make_service(conn, FakeMarket([bar(14)], [split(17)])).add("ZZT")
    [result] = make_service(conn, FakeMarket()).refresh("ZZT")
    assert result.warnings == ("no prices returned", "no splits returned, existing ones kept", "no listing date")
    assert (count(conn, "prices"), count(conn, "corporate_actions")) == (1, 1)


def test_split_list_interrupted_midway_changes_nothing(conn):
    make_service(conn, FakeMarket([bar(14)], [split(14), split(17)])).add("ZZT")

    class Interrupted(FakeMarket):
        def fetch_actions(self, ticker):
            yield split(14)
            raise MassiveError("down")

    with pytest.raises(MassiveError):
        make_service(conn, Interrupted([bar(14, "101")])).refresh("ZZT")
    assert (count(conn, "corporate_actions"), count(conn, "price_revisions")) == (2, 0)


def test_failure_while_fetching_leaves_no_asset_and_a_failed_run(conn):
    with pytest.raises(MassiveError):
        make_service(conn, FakeMarket([bar(14)], error=MassiveError("down"))).add("ZZT")
    assert conn.execute("select count(*) from assets where ticker = 'ZZT'").fetchone()[0] == 0
    assert conn.execute("select status, error from ingestion_runs").fetchall() == [("failed", "down")]


def test_failure_while_writing_leaves_no_asset_and_a_failed_run(conn):
    class BrokenPrices(PostgresPriceRepository):
        def upsert(self, asset_id, source_id, record):
            raise RuntimeError("disk full")

    service = make_service(conn, FakeMarket([bar(14)]))
    service._prices = BrokenPrices(conn)
    with pytest.raises(RuntimeError):
        service.add("ZZT")
    assert conn.execute("select count(*) from assets where ticker = 'ZZT'").fetchone()[0] == 0
    assert conn.execute("select status, error from ingestion_runs").fetchall() == [("failed", "disk full")]


def test_unknown_ticker_leaves_no_trace(conn):
    with pytest.raises(UnknownTicker):
        make_service(conn, FakeMarket(info=None)).add("ZZT")
    with pytest.raises(UnknownTicker):
        make_service(conn, FakeMarket()).refresh("ZZT")
    assert count(conn, "ingestion_runs") == 0


def test_macro_asset_is_refused_without_any_call(conn):
    market = FakeMarket()
    with pytest.raises(UnsupportedAsset):
        make_service(conn, market).add("us_gdp")
    with pytest.raises(UnsupportedAsset):
        make_service(conn, market).refresh("us_gdp")
    assert market.calls == []


@pytest.mark.parametrize("error", [MassiveError("down"), KeyError("c"), TypeError("bad payload")])
def test_one_failing_stock_does_not_stop_the_others(conn, error):
    make_service(conn, FakeMarket([bar(14)])).add("ZZA")
    make_service(conn, FakeMarket([bar(14)], info=INFO.model_copy(update={"ticker": "ZZB"}))).add("ZZB")

    class FailsOnZZA(FakeMarket):
        def fetch_prices(self, request):
            if request.ticker == "ZZA":
                raise error
            return super().fetch_prices(request)

    results = make_service(conn, FailsOnZZA([bar(14)])).refresh()
    assert [type(r).__name__ for r in results] == ["SyncFailure", "SyncResult"]
    assert (results[0].ticker, results[0].error) == ("ZZA", str(error))


def test_the_window_starts_at_the_listing_date_and_the_asset_remembers_it(conn):
    market = FakeMarket([bar(18)], info=LISTED)
    make_service(conn, market).add("ZZT")
    assert market.calls[1].start == date(2025, 11, 10)
    assert conn.execute("select listed_on from assets where ticker = 'ZZT'").fetchone()[0] == date(2025, 11, 10)


def test_an_asset_listed_today_asks_for_no_prices(conn):
    market = FakeMarket(info=LISTED.model_copy(update={"listed_on": date(2025, 11, 19)}))
    result = make_service(conn, market).add("ZZT")
    assert not any(isinstance(call, FetchRequest) for call in market.calls)
    assert "no prices returned" in result.warnings


def test_a_missing_listing_date_cuts_nothing_and_warns(conn):
    market = FakeMarket([bar(18)])
    result = make_service(conn, market).add("ZZT")
    assert market.calls[1].start == date(2023, 11, 19) and "no listing date" in result.warnings


def test_splits_before_the_listing_date_are_ignored(conn):
    result = make_service(conn, FakeMarket([bar(18)], [split(5), split(17)], info=LISTED)).add("ZZT")
    assert (result.actions_inserted, count(conn, "corporate_actions")) == (1, 1)


def test_refresh_backfills_the_date_once_then_cleans_what_came_before(conn):
    make_service(conn, FakeMarket([bar(5), bar(12), bar(18)], [split(5), split(17)])).add("ZZT")
    market = FakeMarket([bar(12), bar(18)], [split(5), split(17)], info=LISTED)
    [result] = make_service(conn, market).refresh("ZZT")
    assert (result.prices_deleted, result.actions_deleted) == (1, 1)
    assert (count(conn, "prices"), count(conn, "price_revisions"), count(conn, "corporate_actions")) == (2, 1, 1)
    make_service(conn, market).refresh("ZZT")
    assert [call for call in market.calls if isinstance(call, str)] == ["ZZT"]


def test_a_lookup_failure_during_refresh_fails_the_run_and_writes_nothing(conn):
    make_service(conn, FakeMarket([bar(18)])).add("ZZT")

    class LookupDown(FakeMarket):
        def lookup(self, ticker):
            raise MassiveError("down")

    with pytest.raises(MassiveError):
        make_service(conn, LookupDown([bar(18, "101")])).refresh("ZZT")
    assert conn.execute("select status from ingestion_runs order by id desc").fetchone() == ("failed",)
    assert count(conn, "price_revisions") == 0


def test_a_listing_date_in_the_future_is_ignored_and_deletes_nothing(conn):
    make_service(conn, FakeMarket([bar(12), bar(18)])).add("ZZT")
    future = LISTED.model_copy(update={"listed_on": date(2026, 1, 5)})
    [result] = make_service(conn, FakeMarket([bar(18)], info=future)).refresh("ZZT")
    assert count(conn, "prices") == 2 and result.prices_deleted == 0
    assert "listing date 2026-01-05 is in the future, ignored" in result.warnings
    assert conn.execute("select listed_on from assets where ticker = 'ZZT'").fetchone()[0] is None


def test_splits_all_before_the_listing_date_do_not_read_as_missing(conn):
    make_service(conn, FakeMarket([bar(18)], [split(5)])).add("ZZT")
    [result] = make_service(conn, FakeMarket([bar(18)], [split(5)], info=LISTED)).refresh("ZZT")
    assert not any("no splits returned" in warning for warning in result.warnings)
    assert count(conn, "corporate_actions") == 0
