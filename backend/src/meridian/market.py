import argparse
import os
import sys

import httpx
import psycopg

from meridian.domain.models import SyncFailure, SyncResult
from meridian.prices.service import UnknownTicker
from meridian.providers.massive import MassiveProvider
from meridian.wiring import build_price_service


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="meridian.market", description="Add and refresh stock prices and splits")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("add", help="start tracking a stock or ETF").add_argument("ticker")
    commands.add_parser("refresh", help="refresh one or every tracked stock").add_argument("ticker", nargs="?")
    return parser.parse_args(argv)


def describe(result: SyncResult) -> str:
    line = (f"{result.ticker}: prices {result.prices_inserted} inserted, {result.prices_updated} updated, "
            f"{result.prices_deleted} deleted; splits {result.actions_inserted} inserted, "
            f"{result.actions_updated} updated, {result.actions_deleted} deleted")
    return "".join([line, *(f"; warning: {warning}" for warning in result.warnings)])


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    settings = {}
    for name in ("DATABASE_URL", "MASSIVE_API_KEY"):
        if not os.environ.get(name):
            print(f"missing environment variable: {name}", file=sys.stderr)
            return 2
        settings[name] = os.environ[name]
    try:
        # Autocommit so that each stock is durable as soon as its own transaction ends.
        conn = psycopg.connect(settings["DATABASE_URL"], autocommit=True)
    except psycopg.Error as error:
        # The message can echo parts of the URL, password included.
        print(f"cannot connect to the database ({type(error).__name__}): check DATABASE_URL", file=sys.stderr)
        return 1
    with conn, httpx.Client(timeout=30) as client:
        service = build_price_service(conn, MassiveProvider(settings["MASSIVE_API_KEY"], client))
        try:
            results = [service.add(args.ticker)] if args.command == "add" else service.refresh(args.ticker)
        except UnknownTicker as error:
            print(f"{args.command} failed: unknown ticker {error}", file=sys.stderr)
            return 1
        except Exception as error:
            print(f"{args.command} failed: {error}", file=sys.stderr)
            return 1
    for result in results:
        if isinstance(result, SyncFailure):
            print(f"{result.ticker}: failed: {result.error}", file=sys.stderr)
        else:
            print(describe(result))
    return 1 if any(isinstance(result, SyncFailure) for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
