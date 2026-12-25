from datetime import date, timedelta

import psycopg

from meridian.domain.models import MacroChange, Summary
from meridian.sql_loader import load_sql
from meridian.timeline.service import BENCHMARK, ROWS, NoPrices, find_asset_id, tracked_asset_id, warnings_for

# key -> query and the metric it reads in the series of the row
MACRO = {"fed_funds": ("level", "FED_FUNDS"), "us10y": ("level", "US10Y"), "inflation": ("inflation", "CPI"),
         "unemployment": ("level", "UNEMPLOYMENT")}


def build_summary(
    conn: psycopg.Connection, ticker: str, start: date, end: date, today: date, lang: str = "fr"
) -> Summary:
    ticker = ticker.upper()
    params = {"asset_id": tracked_asset_id(conn, ticker), "benchmark_id": find_asset_id(conn, BENCHMARK),
              "start": start, "end": end, "today": today}
    found = conn.execute(load_sql("summary/price"), params).fetchone()
    if found is None:
        raise NoPrices("no_prices_between", ticker=ticker, **{"from": start, "to": end})
    price_return, benchmark_return, partial = found
    both = price_return is not None and benchmark_return is not None
    lacking = price_return is not None and benchmark_return is None
    return Summary(
        ticker=ticker, start=start, end=end, partial=partial, price_return=price_return,
        benchmark_return=benchmark_return, spread=price_return - benchmark_return if both else None,
        macro=tuple(_change(conn, row, params, lang) for row in ROWS if row.key in MACRO),
        warnings=warnings_for(conn, params["benchmark_id"], lacking, min(end, today - timedelta(days=1)), "month"))


def _change(conn: psycopg.Connection, row, params: dict, lang: str) -> MacroChange:
    query, metric = MACRO[row.key]
    before, after = conn.execute(
        load_sql(f"summary/{query}"), params | {"series": row.series, "metric": metric}).fetchone()
    label, description = row.text(lang)
    return MacroChange(key=row.key, label=label, description=description, unit=row.unit, before=before, after=after)
