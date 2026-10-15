import argparse
import os
import sys
from datetime import date

import httpx
import psycopg

from meridian.domain.models import FetchRequest
from meridian.providers.fred import SERIES, FredProvider
from meridian.wiring import build_ingestion_service


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="meridian.ingest", description="Ingest a FRED series into Meridian")
    parser.add_argument("ticker", choices=sorted(SERIES))
    parser.add_argument("--start", type=date.fromisoformat)
    parser.add_argument("--end", type=date.fromisoformat)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    settings = {}
    for name in ("DATABASE_URL", "FRED_API_KEY"):
        if name not in os.environ:
            print(f"missing environment variable: {name}", file=sys.stderr)
            return 2
        settings[name] = os.environ[name]
    with psycopg.connect(settings["DATABASE_URL"]) as conn, httpx.Client(timeout=30) as client:
        service = build_ingestion_service(conn)
        provider = FredProvider(settings["FRED_API_KEY"], client)
        try:
            result = service.run(provider, FetchRequest(ticker=args.ticker, start=args.start, end=args.end))
        except Exception as error:
            conn.commit()
            print(f"ingestion failed: {error}", file=sys.stderr)
            return 1
        conn.commit()
    print(f"run {result.run_id}: {result.inserted} inserted, {result.skipped} skipped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
