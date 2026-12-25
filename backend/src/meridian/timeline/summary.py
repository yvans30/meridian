from datetime import date, timedelta

import psycopg

from meridian.domain.models import Change, Filing, FilingMetric, Summary
from meridian.sql_loader import load_sql
from meridian.timeline.service import (
    BENCHMARK, FUNDAMENTAL_ROWS, ROWS, NoPrices, find_asset_id, fiscal_label, has_fundamentals, tracked_asset_id,
    warnings_for,
)

# key -> query and the metric it reads in the series of the row
TWELVE_MONTHS = ("revenue_ttm", "net_income_ttm", "operating_margin_ttm", "free_cash_flow_ttm")
FILED = ("revenue", "net_income", "eps_diluted")
TEXTS = {row.key: row for row in FUNDAMENTAL_ROWS}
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
        **(_fundamentals(conn, params, lang) if has_fundamentals(conn, params["asset_id"]) else {}),
        warnings=warnings_for(conn, params["benchmark_id"], lacking, min(end, today - timedelta(days=1)), "month"))


def _change(conn: psycopg.Connection, row, params: dict, lang: str) -> Change:
    query, metric = MACRO[row.key]
    before, after = conn.execute(
        load_sql(f"summary/{query}"), params | {"series": row.series, "metric": metric}).fetchone()
    label, description = row.text(lang)
    return Change(key=row.key, label=label, description=description, unit=row.unit, before=before, after=after)


def _fundamentals(conn: psycopg.Connection, params: dict, lang: str) -> dict:
    known = params | {"before": params["start"] - timedelta(days=1), "after": min(params["end"], params["today"])}
    before, after = conn.execute(load_sql("summary/fundamentals"), known).fetchall()
    changes = tuple(
        Change(key=key, label=TEXTS[key].text(lang)[0], description=TEXTS[key].text(lang)[1], unit=TEXTS[key].unit,
               before=before[i], after=after[i])
        for i, key in enumerate(TWELVE_MONTHS))
    filings = tuple(_filing(found, lang) for found in conn.execute(load_sql("summary/filings"), known).fetchall())
    return {"fundamentals": changes, "filings": filings}


def _filing(found: tuple, lang: str) -> Filing:
    label, published_at, *figures = found
    metrics = tuple(
        FilingMetric(key=key, label=TEXTS[key].text(lang)[0], description=TEXTS[key].text(lang)[1],
                     unit=TEXTS[key].unit, value=figures[2 * i], change=figures[2 * i + 1])
        for i, key in enumerate(FILED))
    return Filing(label=fiscal_label(label, lang), published_at=published_at, metrics=metrics)
