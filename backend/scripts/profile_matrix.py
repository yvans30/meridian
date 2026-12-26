"""Time each SQL row of the matrix: python scripts/profile_matrix.py NFLX day 500 [--top 12]."""
import argparse
import os
import time
from datetime import date
from pathlib import Path

import psycopg

from meridian.sql_loader import load_sql

MATRIX_SQL = Path(__file__).resolve().parents[1] / "src" / "meridian" / "sql" / "matrix"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("ticker"), parser.add_argument("granularity"), parser.add_argument("count", type=int)
    parser.add_argument("--top", type=int, default=12)
    args = parser.parse_args()
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        def asset_id(ticker: str) -> int:
            return conn.execute("select id from assets where ticker = %s", [ticker]).fetchone()[0]

        params = {"asset_id": asset_id(args.ticker.upper()), "benchmark_id": asset_id("SPY"), "until": None,
                  "granularity": args.granularity, "count": args.count, "today": date.today()}
        timings = []
        for name in sorted(path.stem for path in MATRIX_SQL.glob("*.sql")):
            sql = load_sql(f"matrix/{name}")
            conn.execute(sql, params).fetchall()  # warm the cache: the second run is the one measured
            started = time.perf_counter()
            conn.execute(sql, params).fetchall()
            timings.append((time.perf_counter() - started, name))
    for seconds, name in sorted(timings, reverse=True)[:args.top]:
        print(f"{seconds:7.3f}s  {name}")
    print(f"{sum(seconds for seconds, _ in timings):7.3f}s  total ({len(timings)} rows)")


if __name__ == "__main__":
    main()
