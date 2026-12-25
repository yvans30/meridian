from datetime import UTC, datetime, timedelta

OBSERVATION_SQL = (
    "insert into observations (asset_id, metric_id, source_id, period_start, period_end) "
    "values (%s, %s, %s, %s, %s) returning id"
)
VINTAGE_SQL = (
    "insert into observation_vintages (observation_id, value, published_at, published_at_source, revision_number) "
    "values (%s, %s, %s, %s, %s)"
)


def add_observation(conn, ref, period_start, period_end, vintages):
    params = [ref.asset, ref.metric, ref.source, period_start, period_end]
    observation_id = conn.execute(OBSERVATION_SQL, params).fetchone()[0]
    for revision, (value, published_at, source) in enumerate(vintages):
        conn.execute(VINTAGE_SQL, [observation_id, value, published_at, source, revision])
    return observation_id


def add_stock(conn, ticker, bars):
    asset_id = conn.execute("insert into assets (ticker, name, asset_type) values (%s, %s, 'STOCK') returning id",
                            [ticker, ticker]).fetchone()[0]
    source_id = conn.execute("select id from sources where provider = 'massive'").fetchone()[0]
    for trade_date, (close, volume) in bars.items():
        conn.execute("insert into prices (asset_id, trade_date, source_id, close, volume) values (%s, %s, %s, %s, %s)",
                     [asset_id, trade_date, source_id, close, volume])
    return asset_id


def add_split(conn, asset_id, ex_date, ratio):
    conn.execute("insert into corporate_actions (asset_id, ex_date, action_type, source_id, ratio) "
                 "select %s, %s, 'split', id, %s from sources where provider = 'massive'", [asset_id, ex_date, ratio])


def add_values(conn, ticker, metric_code, period_start, period_end, values):
    observation_id = conn.execute(
        "insert into observations (asset_id, metric_id, source_id, period_start, period_end) "
        "select a.id, m.id, s.id, %s, %s from assets a, metrics m, sources s "
        "where a.ticker = %s and m.code = %s and s.provider = 'fred' returning id",
        [period_start, period_end, ticker, metric_code]).fetchone()[0]
    for revision, value in enumerate(values):
        # Published the day after the period ends, a revision one day later each.
        published_at = datetime.fromisoformat(str(period_end)).replace(tzinfo=UTC) + timedelta(days=1 + revision)
        conn.execute(VINTAGE_SQL, [observation_id, value, published_at, "source", revision])


def add_company(conn, ticker):
    return conn.execute("insert into assets (ticker, name, asset_type) values (%s, %s, 'STOCK') returning id",
                        [ticker, ticker]).fetchone()[0]


def add_fact(conn, ticker, code, start, end, value, published):
    observation_id = conn.execute(
        "insert into observations (asset_id, metric_id, source_id, period_start, period_end) "
        "select a.id, m.id, s.id, %s, %s from assets a, metrics m, sources s "
        "where a.ticker = %s and m.code = %s and s.provider = 'sec_edgar' returning id",
        [start, end, ticker, code]).fetchone()[0]
    published_at = datetime.fromisoformat(published).replace(tzinfo=UTC)
    conn.execute(VINTAGE_SQL, [observation_id, value, published_at, "source", 0])


def add_vintages(conn, ticker, metric_code, period_start, period_end, vintages):
    observation_id = conn.execute(
        "insert into observations (asset_id, metric_id, source_id, period_start, period_end) "
        "select a.id, m.id, s.id, %s, %s from assets a, metrics m, sources s "
        "where a.ticker = %s and m.code = %s and s.provider = 'fred' returning id",
        [period_start, period_end, ticker, metric_code]).fetchone()[0]
    for revision, (value, published) in enumerate(vintages):
        published_at = datetime.fromisoformat(published).replace(tzinfo=UTC)
        conn.execute(VINTAGE_SQL, [observation_id, value, published_at, "source", revision])
