from helpers import add_stock

from meridian import refresh


def test_tracked_stocks_leave_out_funds_and_assets_without_prices(conn):
    add_stock(conn, "ZZA", {"2025-10-31": ("1", "1")})
    add_stock(conn, "ZZB", {"2025-10-31": ("1", "1")})
    conn.execute("update assets set asset_type = 'ETF' where ticker = 'ZZB'")
    conn.execute("insert into assets (ticker, name, asset_type) values ('ZZC', 'ZZC', 'STOCK')")
    assert refresh.tracked_stocks(conn) == ["ZZA"]


def test_refresh_updates_prices_then_macro_then_fundamentals(monkeypatch):
    calls = []
    for module, code in [(refresh.market, 0), (refresh.ingest, 0), (refresh.ingest_edgar, 1)]:
        monkeypatch.setattr(module, "main", lambda argv, name=module.__name__, code=code: calls.append(
            (name.rsplit(".", 1)[-1], *argv)) or code)
    monkeypatch.setattr(refresh, "stocks_from_database", lambda: ["AAPL", "NFLX"])
    monkeypatch.setenv("DATABASE_URL", "postgres://unused")
    assert refresh.main([]) == 1
    assert calls == [("market", "refresh"), ("ingest", "US_FED_FUNDS"), ("ingest", "US10Y"), ("ingest", "US_CPI_NSA"),
                     ("ingest", "US_UNEMPLOYMENT"), ("ingest_edgar", "AAPL"), ("ingest_edgar", "NFLX")]


def test_refresh_needs_the_database(monkeypatch, capsys):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert refresh.main([]) == 2
    assert "DATABASE_URL" in capsys.readouterr().err
