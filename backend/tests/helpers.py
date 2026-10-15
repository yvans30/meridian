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
