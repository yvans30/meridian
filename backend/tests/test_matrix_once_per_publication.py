from datetime import date
from decimal import Decimal

import pytest
from helpers import add_fact, add_vintages

from meridian.timeline.service import FUNDAMENTAL_ROWS, build_matrix

SESSIONS = ["2025-07-24", "2025-07-25", "2025-11-04", "2025-11-05", "2025-11-06", "2025-12-01", "2025-12-02"]
SHARED = {row.key for row in FUNDAMENTAL_ROWS} | {"inflation", "unemployment", "fed_funds"}


@pytest.fixture
def daily(conn, facts):
    for session in SESSIONS:
        conn.execute("insert into prices (asset_id, trade_date, source_id, close, volume) "
                     "select a.id, %s, s.id, 100, 1 from assets a, sources s "
                     "where a.ticker = 'ZZA' and s.provider = 'massive'", [session])
    add_fact(conn, "ZZA", "REVENUE", "2025-07-01", "2025-09-30", 130, "2025-11-05")
    add_vintages(conn, "US_UNEMPLOYMENT", "UNEMPLOYMENT", "2025-10-01", "2025-10-31",
                 [("4.5", "2025-11-06T13:30:00Z"), ("4.6", "2025-12-02T13:30:00Z")])


def shared_rows(matrix):
    return {row.key: row for row in matrix.rows if row.key in SHARED}


@pytest.mark.parametrize("today", [date(2025, 12, 16), date(2025, 11, 5)])
def test_each_day_reads_what_a_single_column_ending_that_day_reads(conn, daily, today):
    whole = build_matrix(conn, "ZZA", "day", 40, None, today, with_fundamentals=True)
    rows = shared_rows(whole)
    assert len(rows) == 25
    if today == date(2025, 12, 16):
        assert set(rows["revenue"].values) == {None, 100, 130}
        assert set(rows["unemployment"].values) == {None, Decimal("4.4"), Decimal("4.5"), Decimal("4.6")}
    for index, period in enumerate(whole.periods):
        alone = shared_rows(build_matrix(conn, "ZZA", "day", 1, period.end, today, with_fundamentals=True))
        for key, row in rows.items():
            mark = row.marks[index] if row.marks else None
            alone_mark = alone[key].marks[0] if alone[key].marks else None
            assert (row.values[index], mark) == (alone[key].values[0], alone_mark), (key, period.end)


def test_the_publication_days_are_read_once_per_row(conn, daily):
    asset_id = conn.execute("select id from assets where ticker = 'ZZA'").fetchone()[0]

    def days(sql, params):
        return sorted(day for (day,) in conn.execute(sql, params))

    revenue = days("select * from fund_publications(%s, %s)", [asset_id, ["REVENUE"]])
    assert revenue == [date(2025, 7, 25), date(2025, 11, 5)]
    assert days("select * from fund_publications(%s, %s)", [asset_id, ["OPERATING_CASH", "REVENUE"]]) == revenue
    assert days("select * from macro_publications('US_UNEMPLOYMENT', 'UNEMPLOYMENT')", []) == [
        date(2025, 10, 1), date(2025, 11, 6), date(2025, 12, 2)]
