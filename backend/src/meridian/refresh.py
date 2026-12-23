import os
import sys

import psycopg

from meridian import ingest, ingest_edgar, market
from meridian.sql_loader import load_sql
from meridian.timeline.service import ROWS


def tracked_stocks(conn: psycopg.Connection) -> list[str]:
    return [ticker for ticker, _, kind, *_ in conn.execute(load_sql("tracked_assets")) if kind == "STOCK"]


def stocks_from_database() -> list[str]:
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        return tracked_stocks(conn)


def main(argv: list[str] | None = None) -> int:
    if not os.environ.get("DATABASE_URL"):
        print("missing environment variable: DATABASE_URL", file=sys.stderr)
        return 2
    codes = [market.main(["refresh"])]
    codes += [ingest.main([row.series]) for row in ROWS if row.series]
    codes += [ingest_edgar.main([ticker]) for ticker in stocks_from_database()]
    return max(codes)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
