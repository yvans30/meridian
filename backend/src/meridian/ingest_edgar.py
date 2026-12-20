import argparse
import os
import sys

import psycopg

from meridian.domain.models import FetchRequest
from meridian.providers.edgar import EdgarClient, EdgarProvider
from meridian.repositories.postgres import PostgresAssetRepository, PostgresCompanyRepository
from meridian.wiring import build_ingestion_service


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="meridian.ingest_edgar", description="Ingest US fundamentals from SEC EDGAR")
    parser.add_argument("ticker")
    return parser.parse_args(argv)


def run(conn: psycopg.Connection, ticker: str, client: EdgarClient) -> int:
    ticker = ticker.upper()
    if PostgresAssetRepository(conn).get_by_ticker(ticker) is None:
        print(f"unknown asset {ticker}: run python -m meridian.market add {ticker}", file=sys.stderr)
        return 1
    companies = PostgresCompanyRepository(conn)
    cik = companies.cik(ticker)
    if cik is None:
        cik = client.ticker_index().get(ticker)
        if cik is None:
            print(f"{ticker} is not in the SEC ticker file", file=sys.stderr)
            return 1
        companies.save_cik(ticker, cik)
    if year_end := client.submissions(cik).get("fiscalYearEnd"):
        companies.save_fiscal_year_end(ticker, year_end)
    provider = EdgarProvider(client, cik)
    result = build_ingestion_service(conn).run(provider, FetchRequest(ticker=ticker))
    print(f"run {result.run_id}: {result.inserted} inserted, {result.skipped} skipped")
    for metric in provider.missing:
        print(f"warning: {metric} missing for {ticker}", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    for name in ("DATABASE_URL", "SEC_USER_AGENT"):
        if name not in os.environ:
            print(f"missing environment variable: {name}", file=sys.stderr)
            return 2
    client = EdgarClient(os.environ["SEC_USER_AGENT"])
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        try:
            code = run(conn, args.ticker, client)
        except Exception as error:
            conn.commit()
            print(f"ingestion failed: {error}", file=sys.stderr)
            return 1
        conn.commit()
    return code


if __name__ == "__main__":
    sys.exit(main())
