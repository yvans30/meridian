from decimal import Decimal

import psycopg
import pytest


def add_price(conn, ref, close="100", volume="10"):
    conn.execute("insert into prices (asset_id, trade_date, source_id, close, volume) "
                 "values (%s, '2025-03-03', %s, %s, %s)", [ref.asset, ref.source, close, volume])


def add_split(conn, ref, ratio="10", action_type="split"):
    conn.execute("insert into corporate_actions (asset_id, ex_date, action_type, source_id, ratio) "
                 "values (%s, '2025-11-17', %s, %s, %s)", [ref.asset, action_type, ref.source, ratio])


def price_revisions(conn):
    return conn.execute("select operation, old_close, new_close from price_revisions order by id").fetchall()


def test_update_and_delete_of_a_price_are_audited(conn, ref):
    add_price(conn, ref)
    conn.execute("update prices set close = 101")
    conn.execute("delete from prices")
    assert price_revisions(conn) == [("update", Decimal("100"), Decimal("101")), ("delete", Decimal("101"), None)]


def test_update_without_change_is_not_audited(conn, ref):
    add_price(conn, ref)
    conn.execute("update prices set close = 100.0, volume = 10")
    assert price_revisions(conn) == []


def test_a_volume_only_change_is_audited(conn, ref):
    add_price(conn, ref)
    conn.execute("update prices set volume = 11")
    rows = conn.execute("select operation, old_volume, new_volume from price_revisions").fetchall()
    assert rows == [("update", Decimal("10"), Decimal("11"))]


def test_split_update_with_an_unchanged_ratio_is_not_audited(conn, ref):
    add_split(conn, ref)
    conn.execute("update corporate_actions set ratio = 10.0")
    assert conn.execute("select count(*) from corporate_action_revisions").fetchone()[0] == 0


def test_split_change_and_removal_are_audited(conn, ref):
    add_split(conn, ref)
    conn.execute("update corporate_actions set ratio = 7")
    conn.execute("delete from corporate_actions")
    rows = conn.execute("select operation, old_ratio, new_ratio from corporate_action_revisions order by id").fetchall()
    assert rows == [("update", Decimal("10"), Decimal("7")), ("delete", Decimal("7"), None)]


@pytest.mark.parametrize("ratio, action_type", [("0", "split"), (None, "split"), ("10", "dividend")])
def test_invalid_actions_are_rejected(conn, ref, ratio, action_type):
    with pytest.raises(psycopg.errors.CheckViolation):
        add_split(conn, ref, ratio, action_type)


def test_massive_source_is_seeded(conn):
    assert conn.execute("select count(*) from sources where provider = 'massive'").fetchone()[0] == 1
