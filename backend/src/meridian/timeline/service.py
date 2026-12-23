from datetime import date, timedelta
from typing import NamedTuple

import psycopg

from meridian.domain.models import CellMark, Matrix, MatrixPeriod, MatrixRow
from meridian.sql_loader import load_sql

BENCHMARK = "SPY"


class NoPrices(Exception):
    pass


DAILY = " En vue jour et semaine : dernière valeur déjà publiée à la fin de la colonne."


class Row(NamedTuple):
    key: str
    label: str
    unit: str
    description: str
    series: str | None = None
    daily: bool = False


ROWS = (
    Row("close", "Clôture ajustée", "usd",
        "Dernier cours de clôture de la période, corrigé des splits pour rester comparable dans le temps : après un "
        "split de 10 pour 1, les anciens cours sont divisés par 10."),
    Row("return", "Rendement", "percent",
        "Variation du cours en % entre la dernière clôture avant la période et la dernière clôture de la période, "
        "splits compris."),
    Row("spread", "Écart au S&P 500", "points",
        "Rendement de l'action moins celui du marché américain (SPY, le fonds qui réplique le S&P 500) sur les mêmes "
        "séances, en points de % : -5 veut dire 5 points de moins que le marché."),
    Row("volume", "Volume ajusté", "shares",
        "Nombre d'actions échangées sur la période, en millions, corrigé des splits pour rester comparable."),
    Row("fed_funds", "Taux Fed", "percent",
        "Taux auquel les banques américaines se prêtent au jour le jour, piloté par la Réserve fédérale : moyenne des "
        "mois de la période." + DAILY, "US_FED_FUNDS"),
    Row("us10y", "Taux 10 ans", "percent",
        "Taux auquel l'État américain emprunte pour 10 ans, référence des taux longs : dernière valeur quotidienne de "
        "la période.", "US10Y", daily=True),
    Row("inflation", "Inflation sur un an", "percent",
        "Hausse des prix à la consommation aux États-Unis sur un an (indice CPI non désaisonnalisé), au dernier mois "
        "mesuré de la période : 3 veut dire des prix 3 % plus hauts qu'un an avant." + DAILY, "US_CPI_NSA"),
    Row("unemployment", "Chômage", "percent",
        "Part de la population active américaine qui cherche un emploi sans en avoir, au dernier mois mesuré de la "
        "période." + DAILY, "US_UNEMPLOYMENT"),
)


FUNDAMENTALS = (
    ("revenue", "Revenu", "usd_total",
     "Chiffre d'affaires : l'argent facturé aux clients pour les produits et services vendus, avant toute dépense."),
    ("net_income", "Résultat net", "usd_total",
     "Ce qui reste du chiffre d'affaires une fois payées toutes les charges, intérêts et impôts compris ; négatif en "
     "cas de perte, parfois à cause d'un élément ponctuel."),
    ("eps_diluted", "Résultat par action", "usd",
     "Résultat net divisé par le nombre d'actions, en comptant celles qui peuvent encore être créées (options, "
     "obligations convertibles), corrigé des splits. Les sociétés ne publient pas le 4e trimestre seul : il garde le "
     "3e jusqu'au trimestre suivant."),
    ("operating_income", "Résultat d'exploitation", "usd_total",
     "Ce que rapporte l'activité elle-même : chiffre d'affaires moins les coûts de fonctionnement, avant intérêts, "
     "impôts et éléments financiers."),
    ("operating_cash_flow", "Flux d'exploitation", "usd_total",
     "Argent réellement entré en caisse grâce à l'activité ; il diffère du résultat à cause des délais de paiement et "
     "des charges sans sortie d'argent."),
    ("capex", "Investissements", "usd_total",
     "Capex : argent dépensé pour acheter ou améliorer des biens durables (bâtiments, serveurs, machines)."),
    ("free_cash_flow", "Free cash flow", "usd_total",
     "Flux de trésorerie disponible : flux d'exploitation moins investissements, l'argent qui reste pour rembourser "
     "des dettes, racheter des actions ou verser des dividendes."),
)
WHEN = ("Source : dépôts auprès de la SEC ; chaque colonne montre le dernier chiffre déjà déposé à sa date de fin "
        "(gras le jour du dépôt, gris ensuite).")
FUNDAMENTAL_ROWS = tuple(
    Row(key + suffix, label + shown, unit, f"{what} {detail} {WHEN}")
    for key, label, amount, what in FUNDAMENTALS
    for suffix, shown, unit, detail in (
        ("", "", amount, "Chiffre du dernier trimestre."),
        ("_yoy", ", sur un an", "percent", "Variation en % par rapport au même trimestre un an plus tôt."),
        ("_ttm", ", 12 mois", amount, "Cumul des 4 derniers trimestres (12 mois glissants)."))
) + (Row("operating_margin_ttm", "Marge d'exploitation, 12 mois", "percent",
         "Part du chiffre d'affaires qui reste en résultat d'exploitation, sur les 12 derniers mois : 30 veut dire "
         f"30 $ de résultat pour 100 $ de ventes. {WHEN}"),)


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
    rows = tuple(_row(conn, row, row.key, periods, params, marked_only=True) for row in ROWS)
    if with_fundamentals and _has_fundamentals(conn, asset_id):
        rows += tuple(_row(conn, row, f"fund_{row.key}", periods, params) for row in FUNDAMENTAL_ROWS)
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


def _has_fundamentals(conn: psycopg.Connection, asset_id: int) -> bool:
    return conn.execute(
        "select exists (select 1 from observations o join metrics m on m.id = o.metric_id "
        "where o.asset_id = %s and m.category = 'Fundamentals')", [asset_id]).fetchone()[0]


def _row(
    conn: psycopg.Connection, row: Row, sql: str, periods: tuple[MatrixPeriod, ...], params: dict,
    marked_only: bool = False,
) -> MatrixRow:
    found = {start: rest for start, *rest in conn.execute(load_sql(f"matrix/{sql}"), params).fetchall()}
    cells = [found.get(period.start) for period in periods]
    marks = tuple(CellMark(label=cell[1], published_at=cell[2], is_new=cell[3])
                  if cell and cell[0] is not None and len(cell) > 1 and cell[2] is not None else None for cell in cells)
    if marked_only and not any(marks):
        marks = ()
    return MatrixRow(key=row.key, label=row.label, description=row.description, unit=row.unit,
                     values=tuple(cell[0] if cell else None for cell in cells), marks=marks)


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
