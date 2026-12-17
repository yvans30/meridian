from datetime import date
from decimal import Decimal

from meridian.domain.models import AssetInfo, CorporateAction, PriceRecord
from meridian.repositories.postgres import (
    PostgresAssetRepository, PostgresCorporateActionRepository, PostgresIngestionRunRepository, PostgresPriceRepository,
)


def record(close, day=date(2025, 3, 3)):
    return PriceRecord(trade_date=day, close=Decimal(close), volume=Decimal("10"))


def split(day, ratio="10"):
    return CorporateAction(ex_date=day, action_type="split", ratio=Decimal(ratio))


def test_price_upsert_reports_what_happened(conn, ref):
    prices = PostgresPriceRepository(conn)
    outcomes = [prices.upsert(ref.asset, ref.source, record(c)) for c in ("100", "100.00", "101")]
    assert outcomes == ["inserted", "unchanged", "updated"]
    assert conn.execute("select count(*) from price_revisions").fetchone()[0] == 1


def test_action_upsert_reports_what_happened(conn, ref):
    actions = PostgresCorporateActionRepository(conn)
    day = date(2025, 11, 17)
    outcomes = [actions.upsert(ref.asset, ref.source, split(day, r)) for r in ("10", "10.0", "7")]
    assert outcomes == ["inserted", "unchanged", "updated"]
    assert conn.execute("select count(*) from corporate_action_revisions").fetchone()[0] == 1


def test_delete_missing_only_removes_splits_absent_from_the_list(conn, ref):
    actions = PostgresCorporateActionRepository(conn)
    for day in (date(2015, 7, 15), date(2025, 11, 17)):
        actions.upsert(ref.asset, ref.source, split(day))
    other_asset = conn.execute(
        "insert into assets (ticker, name, asset_type) values ('TST2', 'Other', 'STOCK') returning id").fetchone()[0]
    other_source = conn.execute(
        "insert into sources (provider, name) values ('other', 'Other source') returning id").fetchone()[0]
    actions.upsert(other_asset, ref.source, split(date(2015, 7, 15)))
    actions.upsert(ref.asset, other_source, split(date(2016, 7, 15)))
    assert actions.delete_missing(ref.asset, ref.source, [date(2025, 11, 17)]) == 1
    assert actions.count(ref.asset, ref.source) == 1
    assert (actions.count(other_asset, ref.source), actions.count(ref.asset, other_source)) == (1, 1)


def test_created_stock_is_tracked_and_macro_asset_is_not(conn, ref):
    assets = PostgresAssetRepository(conn)
    info = AssetInfo(ticker="ZZT", name="Test Co", asset_type="STOCK", country="USA", currency="USD")
    assert assets.create(info).asset_type == "STOCK"
    tickers = [a.ticker for a in assets.list_tracked()]
    assert "ZZT" in tickers and "TST" not in tickers


def test_run_duration_is_measured(conn, ref):
    runs = PostgresIngestionRunRepository(conn)
    run_id = runs.start(ref.source, "x")
    conn.execute("select pg_sleep(0.05)")
    runs.finish(run_id, "succeeded")
    assert conn.execute("select finished_at > started_at from ingestion_runs where id = %s", [run_id]).fetchone()[0]


def test_listing_date_is_stored_read_and_set_later(conn, ref):
    assets = PostgresAssetRepository(conn)
    info = AssetInfo(ticker="ZZT", name="Test Co", asset_type="STOCK", country="USA", currency="USD",
                     listed_on=date(2026, 6, 12))
    created = assets.create(info)
    assert created.listed_on == date(2026, 6, 12)
    assert assets.get_by_ticker("ZZT").listed_on == date(2026, 6, 12)
    assert [a.listed_on for a in assets.list_tracked() if a.ticker == "ZZT"] == [date(2026, 6, 12)]
    assert assets.get_by_ticker("TST").listed_on is None
    assets.set_listed_on(ref.asset, date(2020, 1, 2))
    assert assets.get_by_ticker("TST").listed_on == date(2020, 1, 2)


def test_delete_before_removes_older_rows_of_that_asset_only_and_audits_them(conn, ref):
    prices, actions = PostgresPriceRepository(conn), PostgresCorporateActionRepository(conn)
    other = conn.execute(
        "insert into assets (ticker, name, asset_type) values ('TST2', 'Other', 'STOCK') returning id").fetchone()[0]
    for asset in (ref.asset, other):
        for day in (date(2025, 3, 3), date(2025, 3, 4), date(2025, 3, 5)):
            prices.upsert(asset, ref.source, record("100", day))
        for day in (date(2025, 3, 3), date(2025, 3, 5)):
            actions.upsert(asset, ref.source, split(day))
    assert prices.delete_before(ref.asset, date(2025, 3, 5)) == 2
    assert actions.delete_before(ref.asset, date(2025, 3, 5)) == 1
    assert conn.execute("select count(*) from prices where asset_id = %s", [other]).fetchone()[0] == 3
    assert conn.execute("select count(*) from price_revisions where operation = 'delete'").fetchone()[0] == 2
    assert conn.execute("select count(*) from corporate_action_revisions").fetchone()[0] == 1
