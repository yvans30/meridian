from datetime import date, datetime, timezone
from decimal import Decimal

UTC = timezone.utc
VIEW_SQL = (
    "select m.code, v.period_start, v.period_end, v.value, v.published_at, v.published_at_source, v.revision_number "
    "from v_observations v join metrics m on m.id = v.metric_id where v.asset_id = %s order by m.code, v.published_at"
)


def add_price(conn, ref, trade_date, close, volume):
    conn.execute(
        "insert into prices (asset_id, trade_date, source_id, close, volume) values (%s, %s, %s, %s, %s)",
        [ref.asset, trade_date, ref.source, close, volume],
    )


def test_reference_data_is_seeded(conn):
    metrics = {row[0] for row in conn.execute("select code from metrics")}
    tickers = {row[0] for row in conn.execute("select ticker from assets")}
    providers = {row[0] for row in conn.execute("select provider from sources")}
    assert {"PRICE_CLOSE", "VOLUME", "FED_FUNDS", "US10Y", "CPI", "UNEMPLOYMENT", "GDP"} <= metrics
    assert {"US_FED_FUNDS", "US10Y", "US_CPI", "US_UNEMPLOYMENT", "US_GDP"} <= tickers
    assert "fred" in providers


def test_a_price_appears_as_close_and_volume_rows(conn, ref):
    add_price(conn, ref, date(2024, 3, 15), Decimal("878.37"), Decimal("100"))
    rows = conn.execute(VIEW_SQL, [ref.asset]).fetchall()
    assert [row[0] for row in rows] == ["PRICE_CLOSE", "VOLUME"]
    code, period_start, period_end, value, published_at, source, revision = rows[0]
    assert (period_start, period_end, value) == (None, date(2024, 3, 15), Decimal("878.37"))
    assert (published_at, source, revision) == (datetime(2024, 3, 16, tzinfo=UTC), "source", 0)


def test_a_null_volume_produces_no_volume_row(conn, ref):
    add_price(conn, ref, date(2024, 3, 15), Decimal("878.37"), None)
    assert [row[0] for row in conn.execute(VIEW_SQL, [ref.asset])] == ["PRICE_CLOSE"]


def test_vintages_appear_with_their_own_published_at(conn, ref):
    observation_id = conn.execute(
        "insert into observations (asset_id, metric_id, source_id, period_start, period_end) "
        "values (%s, %s, %s, %s, %s) returning id",
        [ref.asset, ref.metric, ref.source, date(2024, 1, 1), date(2024, 3, 31)],
    ).fetchone()[0]
    for revision, (value, day) in enumerate([("100", 25), ("110", 30)]):
        conn.execute(
            "insert into observation_vintages (observation_id, value, published_at, published_at_source, "
            "revision_number) values (%s, %s, %s, 'source', %s)",
            [observation_id, Decimal(value), datetime(2024, 4, day, tzinfo=UTC), revision],
        )
    rows = conn.execute(VIEW_SQL, [ref.asset]).fetchall()
    assert [(row[3], row[4].day, row[6]) for row in rows] == [(Decimal("100"), 25, 0), (Decimal("110"), 30, 1)]
