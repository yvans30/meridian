from datetime import date, timedelta
from typing import NamedTuple

import psycopg

from meridian.domain.models import CellMark, Matrix, MatrixPeriod, MatrixRow
from meridian.sql_loader import load_sql

BENCHMARK = "SPY"


class NoPrices(Exception):
    pass


class Row(NamedTuple):
    key: str
    label: str
    unit: str
    description: str
    series: str | None = None
    daily: bool = False


ROWS = (
    Row("close", "Clôture ajustée", "usd", "Dernière clôture de la période, ajustée des splits."),
    Row("return", "Rendement", "percent",
        "Variation de la clôture ajustée par rapport à la dernière clôture avant la période."),
    Row("spread", "Écart au S&P 500", "points",
        "Rendement de l'actif moins celui de SPY, le fonds qui réplique le S&P 500, sur les mêmes séances, "
        "en points de pourcentage."),
    Row("volume", "Volume ajusté", "shares",
        "Nombre de titres échangés sur la période, ajusté des splits, en millions."),
    Row("fed_funds", "Taux Fed", "percent",
        "Taux directeur de la Réserve fédérale américaine, moyenne des valeurs mensuelles de la période.",
        "US_FED_FUNDS"),
    Row("us10y", "Taux 10 ans", "percent",
        "Taux d'emprunt de l'État américain à 10 ans, dernière valeur quotidienne de la période.",
        "US10Y", daily=True),
    Row("inflation", "Inflation sur un an", "percent",
        "Hausse de l'indice des prix à la consommation sur un an, au dernier mois connu de la période.",
        "US_CPI_NSA"),
    Row("unemployment", "Chômage", "percent",
        "Taux de chômage américain, dernier mois connu de la période.", "US_UNEMPLOYMENT"),
)


FUNDAMENTALS = (
    ("revenue", "Revenu", "Revenu", "usd_total"), ("net_income", "Résultat net", "Résultat net", "usd_total"),
    ("eps_diluted", "Résultat par action", "Résultat par action dilué, ajusté des splits", "usd"),
    ("operating_income", "Résultat d'exploitation", "Résultat d'exploitation", "usd_total"),
    ("operating_cash_flow", "Flux d'exploitation", "Flux de trésorerie d'exploitation", "usd_total"),
    ("capex", "Investissements", "Investissements (capex)", "usd_total"),
    ("free_cash_flow", "Free cash flow", "Free cash flow", "usd_total"),
)
WHEN = "tel que déposé auprès de la SEC, connu à la fin de la période"
FUNDAMENTAL_ROWS = tuple(
    Row(key + suffix, label + shown, unit, f"{what}{detail} {WHEN}.")
    for key, label, what, amount in FUNDAMENTALS
    for suffix, shown, unit, detail in (
        ("", "", amount, ", dernier trimestre,"),
        ("_yoy", ", sur un an", "percent", ", variation du trimestre sur un an,"),
        ("_ttm", ", 12 mois", amount, ", cumul sur 12 mois,"))
) + (Row("operating_margin_ttm", "Marge d'exploitation, 12 mois", "percent",
         f"Résultat d'exploitation sur revenu, cumuls sur 12 mois, {WHEN}."),)


def build_matrix(
    conn: psycopg.Connection, ticker: str, granularity: str, count: int, until: date | None, today: date,
    with_fundamentals: bool = False,
) -> Matrix:
    ticker = ticker.upper()
    asset_id = tracked_asset_id(conn, ticker)
    params = {"asset_id": asset_id, "benchmark_id": find_asset_id(conn, BENCHMARK),
              "granularity": granularity, "count": count, "until": until, "today": today}
    periods = tuple(
        MatrixPeriod(start=start, end=end, partial=partial) for start, end, partial in conn.execute(
            "select * from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s)", params))
    if not periods:
        raise NoPrices(f"no prices for {ticker} up to {until}")
    rows = tuple(
        MatrixRow(key=row.key, label=row.label, description=row.description, unit=row.unit,
                  values=_values(conn, row.key, periods, params))
        for row in ROWS)
    if with_fundamentals and _has_fundamentals(conn, asset_id):
        rows += tuple(_fundamental_row(conn, row, periods, params) for row in FUNDAMENTAL_ROWS)
    return Matrix(ticker=ticker, granularity=granularity, periods=periods, rows=rows,
                  warnings=_warnings(conn, rows, params["benchmark_id"], periods, granularity, today))


def find_asset_id(conn: psycopg.Connection, ticker: str) -> int | None:
    found = conn.execute("select id from assets where ticker = %s", [ticker]).fetchone()
    return found[0] if found else None


def tracked_asset_id(conn: psycopg.Connection, ticker: str) -> int:
    asset_id = find_asset_id(conn, ticker)
    if asset_id is None or not conn.execute(
        "select exists (select 1 from prices where asset_id = %s)", [asset_id]
    ).fetchone()[0]:
        raise NoPrices(f"no prices for {ticker}: run python -m meridian.market add {ticker}")
    return asset_id


def _values(conn: psycopg.Connection, key: str, periods: tuple[MatrixPeriod, ...], params: dict) -> tuple:
    by_period = dict(conn.execute(load_sql(f"matrix/{key}"), params).fetchall())
    return tuple(by_period.get(period.start) for period in periods)


def _has_fundamentals(conn: psycopg.Connection, asset_id: int) -> bool:
    return conn.execute(
        "select exists (select 1 from observations o join metrics m on m.id = o.metric_id "
        "where o.asset_id = %s and m.category = 'Fundamentals')", [asset_id]).fetchone()[0]


def _fundamental_row(
    conn: psycopg.Connection, row: Row, periods: tuple[MatrixPeriod, ...], params: dict
) -> MatrixRow:
    found = {start: rest for start, *rest in conn.execute(load_sql(f"matrix/fund_{row.key}"), params).fetchall()}
    cells = [found.get(period.start) for period in periods]
    return MatrixRow(
        key=row.key, label=row.label, description=row.description, unit=row.unit,
        values=tuple(cell[0] if cell else None for cell in cells),
        marks=tuple(CellMark(label=cell[1], published_at=cell[2], is_new=cell[3]) if cell and cell[0] is not None
                    else None for cell in cells))


def _warnings(
    conn: psycopg.Connection, rows: tuple[MatrixRow, ...], benchmark_id: int | None,
    periods: tuple[MatrixPeriod, ...], granularity: str, today: date,
) -> tuple[str, ...]:
    values = {row.key: row.values for row in rows}
    lacking = any(spread is None and own is not None for spread, own in zip(values["spread"], values["return"]))
    finished = max((period.end for period in periods if period.end < today), default=None)
    return warnings_for(conn, benchmark_id, lacking, finished, granularity)


def warnings_for(
    conn: psycopg.Connection, benchmark_id: int | None, benchmark_lacks: bool, finished: date | None, granularity: str
) -> tuple[str, ...]:
    warnings = []
    if benchmark_id is None:
        warnings.append(f"{BENCHMARK} is not tracked: run market add {BENCHMARK}")
    elif benchmark_lacks:
        warnings.append(f"{BENCHMARK} lacks closes on some dates: run market refresh")
    for row in ROWS:
        if row.series and (warning := _series_warning(conn, row, finished, granularity)):
            warnings.append(warning)
    return tuple(warnings)


def _series_warning(conn: psycopg.Connection, row: Row, finished: date | None, granularity: str) -> str | None:
    last = conn.execute(
        "select max(o.period_end) from observations o join assets a on a.id = o.asset_id where a.ticker = %s",
        [row.series],
    ).fetchone()[0]
    command = f"run python -m meridian.ingest {row.series}"
    if last is None:
        return f"no data for {row.series}: {command}"
    if finished is None or (not row.daily and granularity in ("day", "week")):
        return None
    # A daily series has no value on weekends and holidays; a monthly one is due up to the last month that ended.
    month_end = (finished + timedelta(days=1)).replace(day=1) - timedelta(days=1)
    due = finished - timedelta(days=4) if row.daily else month_end
    return f"{row.series} stops at {last}: {command}" if last < due else None
