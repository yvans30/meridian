from datetime import date
from typing import NamedTuple

import psycopg

from meridian.domain.models import Matrix, MatrixPeriod, MatrixRow
from meridian.sql_loader import load_sql

BENCHMARK = "SPY"


class NoPrices(Exception):
    pass


class Row(NamedTuple):
    key: str
    label: str
    series: str | None = None


ROWS = (
    Row("close", "Clôture ajustée"),
    Row("return", "Rendement %"),
    Row("spread", "Écart au S&P 500 (points)"),
    Row("volume", "Volume ajusté (millions)"),
    Row("fed_funds", "Taux Fed %", "US_FED_FUNDS"),
    Row("us10y", "Taux 10 ans %", "US10Y"),
    Row("inflation", "Inflation sur un an %", "US_CPI_NSA"),
    Row("unemployment", "Chômage %", "US_UNEMPLOYMENT"),
)


def build_matrix(
    conn: psycopg.Connection, ticker: str, granularity: str, count: int, until: date | None, today: date
) -> Matrix:
    ticker = ticker.upper()
    params = {"asset_id": _asset_id(conn, ticker), "benchmark_id": _asset_id(conn, BENCHMARK),
              "granularity": granularity, "count": count, "until": until, "today": today}
    periods = tuple(
        MatrixPeriod(start=start, end=end, partial=partial) for start, end, partial in conn.execute(
            "select * from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s)", params))
    if not periods:
        raise NoPrices(f"no prices for {ticker}" + (f" up to {until}" if until else ""))
    rows = tuple(
        MatrixRow(key=row.key, label=row.label, values=_values(conn, row.key, periods, params)) for row in ROWS)
    return Matrix(ticker=ticker, granularity=granularity, periods=periods, rows=rows,
                  warnings=_warnings(conn, rows, params["benchmark_id"]))


def _asset_id(conn: psycopg.Connection, ticker: str) -> int | None:
    found = conn.execute("select id from assets where ticker = %s", [ticker]).fetchone()
    return found[0] if found else None


def _values(conn: psycopg.Connection, key: str, periods: tuple[MatrixPeriod, ...], params: dict) -> tuple:
    by_period = dict(conn.execute(load_sql(f"matrix/{key}"), params).fetchall())
    return tuple(by_period.get(period.start) for period in periods)


def _warnings(conn: psycopg.Connection, rows: tuple[MatrixRow, ...], benchmark_id: int | None) -> tuple[str, ...]:
    values = {row.key: row.values for row in rows}
    warnings = []
    if benchmark_id is None:
        warnings.append(f"{BENCHMARK} is not tracked: run market add {BENCHMARK}")
    elif any(spread is None and own is not None for spread, own in zip(values["spread"], values["return"])):
        warnings.append(f"{BENCHMARK} lacks closes on some dates: run market refresh")
    for row in ROWS:
        if row.series and not conn.execute(
            "select exists (select 1 from observations o join assets a on a.id = o.asset_id where a.ticker = %s)",
            [row.series],
        ).fetchone()[0]:
            warnings.append(f"no data for {row.series}: run python -m meridian.ingest {row.series}")
    return tuple(warnings)
