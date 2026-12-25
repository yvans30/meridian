from datetime import date, timedelta
from typing import NamedTuple

import psycopg

from meridian.domain.models import CellMark, Matrix, MatrixPeriod, MatrixRow
from meridian.domain.notices import Notice
from meridian.sql_loader import load_sql

BENCHMARK = "SPY"


class NoPrices(Exception):
    def __init__(self, code: str, **params: object):
        self.notice = Notice(code, **params)
        super().__init__(self.notice)


DAILY = " En vue jour et semaine : dernière valeur déjà publiée à la fin de la colonne."
DAILY_EN = " In daily and weekly views: the last value already published at the end of the column."


class Row(NamedTuple):
    key: str
    label: str
    unit: str
    description: str
    series: str | None = None
    daily: bool = False
    english: tuple[str, str] = ("", "")

    def text(self, lang: str) -> tuple[str, str]:
        return self.english if lang == "en" else (self.label, self.description)


ROWS = (
    Row("close", "Clôture ajustée", "usd",
        "Dernier cours de clôture de la période, corrigé des splits pour rester comparable dans le temps : après un "
        "split de 10 pour 1, les anciens cours sont divisés par 10.",
        english=("Adjusted close",
                 "Last closing price of the period, adjusted for splits to stay comparable over time: after a 10-for-1 "
                 "split, older prices are divided by 10.")),
    Row("return", "Rendement", "percent",
        "Variation du cours en % entre la dernière clôture avant la période et la dernière clôture de la période, "
        "splits compris.",
        english=("Return",
                 "Change in price, in %, from the last close before the period to the last close of the period, splits "
                 "included.")),
    Row("spread", "Écart au S&P 500", "points",
        "Rendement de l'action moins celui du marché américain (SPY, le fonds qui réplique le S&P 500) sur les mêmes "
        "séances, en points de % : -5 veut dire 5 points de moins que le marché.",
        english=("Gap to the S&P 500",
                 "Return of the stock minus that of the US market (SPY, the fund that tracks the S&P 500) over the "
                 "same sessions, in percentage points: -5 means 5 points less than the market.")),
    Row("volume", "Volume ajusté", "shares",
        "Nombre d'actions échangées sur la période, en millions, corrigé des splits pour rester comparable.",
        english=("Adjusted volume",
                 "Number of shares traded over the period, in millions, adjusted for splits to stay comparable.")),
    Row("fed_funds", "Taux Fed", "percent",
        "Taux auquel les banques américaines se prêtent au jour le jour, piloté par la Réserve fédérale : moyenne des "
        "mois de la période." + DAILY, "US_FED_FUNDS",
        english=("Fed funds rate",
                 "Rate at which US banks lend to each other overnight, steered by the Federal Reserve: average of the "
                 "months of the period." + DAILY_EN)),
    Row("us10y", "Taux 10 ans", "percent",
        "Taux auquel l'État américain emprunte pour 10 ans, référence des taux longs : dernière valeur quotidienne de "
        "la période.", "US10Y", daily=True,
        english=("10-year yield",
                 "Rate at which the US government borrows for 10 years, the benchmark of long rates: last daily value "
                 "of the period.")),
    Row("inflation", "Inflation sur un an", "percent",
        "Hausse des prix à la consommation aux États-Unis sur un an (indice CPI non désaisonnalisé), au dernier mois "
        "mesuré de la période : 3 veut dire des prix 3 % plus hauts qu'un an avant." + DAILY, "US_CPI_NSA",
        english=("Inflation over a year",
                 "Rise in US consumer prices over a year (CPI, not seasonally adjusted), at the last month measured in "
                 "the period: 3 means prices 3 % higher than a year before." + DAILY_EN)),
    Row("unemployment", "Chômage", "percent",
        "Part de la population active américaine qui cherche un emploi sans en avoir, au dernier mois mesuré de la "
        "période." + DAILY, "US_UNEMPLOYMENT",
        english=("Unemployment",
                 "Share of the US labour force looking for a job without one, at the last month measured in the "
                 "period." + DAILY_EN)),
)


FUNDAMENTALS = (
    ("revenue", "Revenu", "usd_total",
     "Chiffre d'affaires : l'argent facturé aux clients pour les produits et services vendus, avant toute dépense.",
     "Revenue", "Sales: the money billed to customers for the goods and services sold, before any expense."),
    ("net_income", "Résultat net", "usd_total",
     "Ce qui reste du chiffre d'affaires une fois payées toutes les charges, intérêts et impôts compris ; négatif en "
     "cas de perte, parfois à cause d'un élément ponctuel.",
     "Net income", "What is left of revenue once every expense is paid, interest and taxes included; negative for a "
     "loss, sometimes because of a one-off item."),
    ("eps_diluted", "Résultat par action", "usd",
     "Résultat net divisé par le nombre d'actions, en comptant celles qui peuvent encore être créées (options, "
     "obligations convertibles), corrigé des splits. Les sociétés ne publient pas le 4e trimestre seul : il garde le "
     "3e jusqu'au trimestre suivant.",
     "Earnings per share", "Net income divided by the number of shares, counting those that may still be created "
     "(options, convertible bonds), adjusted for splits. Companies do not file the fourth quarter alone: it keeps the "
     "third until the next quarter."),
    ("operating_income", "Résultat d'exploitation", "usd_total",
     "Ce que rapporte l'activité elle-même : chiffre d'affaires moins les coûts de fonctionnement, avant intérêts, "
     "impôts et éléments financiers.",
     "Operating income", "What the business itself earns: revenue minus running costs, before interest, taxes and "
     "financial items."),
    ("operating_cash_flow", "Flux d'exploitation", "usd_total",
     "Argent réellement entré en caisse grâce à l'activité ; il diffère du résultat à cause des délais de paiement et "
     "des charges sans sortie d'argent.",
     "Operating cash flow", "Cash actually brought in by the business; it differs from income because of payment "
     "delays and non-cash expenses."),
    ("capex", "Investissements", "usd_total",
     "Capex : argent dépensé pour acheter ou améliorer des biens durables (bâtiments, serveurs, machines).",
     "Capital expenditure", "Capex: money spent to buy or improve long-lived assets (buildings, servers, machines)."),
    ("free_cash_flow", "Free cash flow", "usd_total",
     "Flux de trésorerie disponible : flux d'exploitation moins investissements, l'argent qui reste pour rembourser "
     "des dettes, racheter des actions ou verser des dividendes.",
     "Free cash flow", "Operating cash flow minus capital expenditure: the money left to repay debt, buy back shares "
     "or pay dividends."),
)
WHEN = ("Source : dépôts auprès de la SEC ; chaque colonne montre le dernier chiffre déjà déposé à sa date de fin "
        "(gras le jour du dépôt, gris ensuite).")
WHEN_EN = ("Source: SEC filings; each column shows the last figure already filed at its end date (bold on the filing "
           "day, grey afterwards).")
VARIANTS = (
    ("", "", "", "Chiffre du dernier trimestre.", "Figure of the last quarter."),
    ("_yoy", ", sur un an", ", over a year", "Variation en % par rapport au même trimestre un an plus tôt.",
     "Change in % from the same quarter a year earlier."),
    ("_ttm", ", 12 mois", ", 12 months", "Cumul des 4 derniers trimestres (12 mois glissants).",
     "Sum of the last 4 quarters (trailing 12 months)."),
)
FUNDAMENTAL_ROWS = tuple(
    Row(key + suffix, label + shown, "percent" if suffix == "_yoy" else amount, f"{what} {detail} {WHEN}",
        english=(label_en + shown_en, f"{what_en} {detail_en} {WHEN_EN}"))
    for key, label, amount, what, label_en, what_en in FUNDAMENTALS
    for suffix, shown, shown_en, detail, detail_en in VARIANTS
) + (Row("operating_margin_ttm", "Marge d'exploitation, 12 mois", "percent",
         "Part du chiffre d'affaires qui reste en résultat d'exploitation, sur les 12 derniers mois : 30 veut dire "
         f"30 $ de résultat pour 100 $ de ventes. {WHEN}",
         english=("Operating margin, 12 months", "Share of revenue left as operating income over the last 12 months: "
                  f"30 means $30 of income for $100 of sales. {WHEN_EN}")),)


def build_matrix(
    conn: psycopg.Connection, ticker: str, granularity: str, count: int, until: date | None, today: date,
    with_fundamentals: bool = False, lang: str = "fr",
) -> Matrix:
    ticker = ticker.upper()
    asset_id = tracked_asset_id(conn, ticker)
    params = {"asset_id": asset_id, "benchmark_id": find_asset_id(conn, BENCHMARK),
              "granularity": granularity, "count": count, "until": until, "today": today}
    periods = tuple(
        MatrixPeriod(start=start, end=end, partial=partial) for start, end, partial in conn.execute(
            "select * from matrix_periods(%(asset_id)s, %(granularity)s, %(count)s, %(until)s, %(today)s)", params))
    if not periods:
        raise NoPrices("no_prices_until", ticker=ticker, until=until)
    rows = tuple(_row(conn, row, row.key, periods, params, lang, marked_only=True) for row in ROWS)
    if with_fundamentals and has_fundamentals(conn, asset_id):
        rows += tuple(_row(conn, row, f"fund_{row.key}", periods, params, lang) for row in FUNDAMENTAL_ROWS)
    return Matrix(ticker=ticker, granularity=granularity, periods=periods, rows=rows,
                  warnings=_warnings(conn, rows, params["benchmark_id"], periods, granularity, today))


def find_asset_id(conn: psycopg.Connection, ticker: str) -> int | None:
    found = conn.execute("select id from assets where ticker = %s", [ticker]).fetchone()
    return found[0] if found else None


def tracked_asset_id(conn: psycopg.Connection, ticker: str) -> int:
    asset_id = find_asset_id(conn, ticker)
    if asset_id is None or not conn.execute(
        "select tracked and exists (select 1 from prices where asset_id = a.id) from assets a where a.id = %s",
        [asset_id]
    ).fetchone()[0]:
        raise NoPrices("asset_untracked", ticker=ticker)
    return asset_id


def has_fundamentals(conn: psycopg.Connection, asset_id: int) -> bool:
    return conn.execute(
        "select exists (select 1 from observations o join metrics m on m.id = o.metric_id "
        "where o.asset_id = %s and m.category = 'Fundamentals')", [asset_id]).fetchone()[0]


def _row(
    conn: psycopg.Connection, row: Row, sql: str, periods: tuple[MatrixPeriod, ...], params: dict, lang: str,
    marked_only: bool = False,
) -> MatrixRow:
    found = {start: rest for start, *rest in conn.execute(load_sql(f"matrix/{sql}"), params).fetchall()}
    cells = [found.get(period.start) for period in periods]
    marks = tuple(CellMark(label=fiscal_label(cell[1], lang), published_at=cell[2], is_new=cell[3])
                  if cell and cell[0] is not None and len(cell) > 1 and cell[2] is not None else None for cell in cells)
    if marked_only and not any(marks):
        marks = ()
    label, description = row.text(lang)
    return MatrixRow(key=row.key, label=label, description=description, unit=row.unit,
                     values=tuple(cell[0] if cell else None for cell in cells), marks=marks)


def fiscal_label(label: str | None, lang: str) -> str | None:
    # The SQL writes the French « T3 2025 »; English says quarter.
    return "Q" + label[1:] if lang == "en" and label and label.startswith("T") else label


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
) -> tuple[Notice, ...]:
    warnings = []
    if benchmark_id is None:
        warnings.append(Notice("benchmark_untracked", ticker=BENCHMARK))
    elif benchmark_lacks:
        warnings.append(Notice("benchmark_gaps", ticker=BENCHMARK))
    for row in ROWS:
        if row.series and (warning := _series_warning(conn, row, finished, granularity)):
            warnings.append(warning)
    return tuple(warnings)


def _series_warning(conn: psycopg.Connection, row: Row, finished: date | None, granularity: str) -> Notice | None:
    last = conn.execute(
        "select max(o.period_end) from observations o join assets a on a.id = o.asset_id where a.ticker = %s",
        [row.series],
    ).fetchone()[0]
    if last is None:
        return Notice("series_missing", series=row.series)
    if finished is None or (not row.daily and granularity in ("day", "week")):
        return None
    # A daily series has no value on weekends and holidays; a monthly one is due up to the last month that ended.
    month_end = (finished + timedelta(days=1)).replace(day=1) - timedelta(days=1)
    due = finished - timedelta(days=4) if row.daily else month_end
    return Notice("series_stale", series=row.series, last=last) if last < due else None
