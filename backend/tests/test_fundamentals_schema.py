import psycopg
import pytest

METRICS = ("REVENUE", "NET_INCOME", "EPS_DILUTED", "OPERATING_INCOME", "OPERATING_CASH", "CAPEX")


def new_asset(conn, ticker):
    return conn.execute("insert into assets (ticker, name, asset_type) values (%s, %s, 'STOCK') returning id",
                        [ticker, ticker]).fetchone()[0]


def test_the_six_fundamental_metrics_are_flows(conn):
    rows = conn.execute("select code, nature from metrics where code = any(%s)", [list(METRICS)]).fetchall()
    assert sorted(rows) == sorted((code, "flow") for code in METRICS)


def test_the_edgar_source_exists(conn):
    assert conn.execute("select count(*) from sources where provider = 'sec_edgar'").fetchone()[0] == 1


def test_an_asset_has_one_identifier_per_scheme(conn):
    asset = new_asset(conn, "AAA")
    conn.execute("insert into asset_identifiers (asset_id, scheme, value) values (%s, 'cik', '1')", [asset])
    with pytest.raises(psycopg.errors.UniqueViolation):
        conn.execute("insert into asset_identifiers (asset_id, scheme, value) values (%s, 'cik', '2')", [asset])


def test_two_share_classes_can_share_a_cik(conn):
    for ticker in ("GOOG", "GOOGL"):
        conn.execute("insert into asset_identifiers (asset_id, scheme, value) values (%s, 'cik', '1652044')",
                     [new_asset(conn, ticker)])


def test_the_fiscal_year_end_is_four_digits(conn):
    asset = new_asset(conn, "BBB")
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("insert into asset_fiscal_calendar (asset_id, fiscal_year_end) values (%s, '12-31')", [asset])
