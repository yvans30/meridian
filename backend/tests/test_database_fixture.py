def test_database_is_postgres_16(conn):
    assert conn.execute("show server_version_num").fetchone()[0].startswith("16")
