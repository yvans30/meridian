import argparse
import os
import sys
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import psycopg

from meridian.domain.models import Matrix, MatrixPeriod
from meridian.timeline.service import NoPrices, build_matrix

GRANULARITIES = ("day", "week", "month", "quarter", "year")
AMOUNTS = ("revenue", "net_income", "operating_income", "operating_cash_flow", "capex", "free_cash_flow")
SCALES = {"volume": 1_000_000} | {key + suffix: 1_000_000 for key in AMOUNTS for suffix in ("", "_ttm")}
UNIT_MARKS = {"percent": " %", "points": " pts"}


def positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="meridian.matrix", description="Show the timeline matrix of a stock")
    parser.add_argument("ticker")
    parser.add_argument("--granularity", choices=GRANULARITIES, default="month")
    parser.add_argument("--periods", type=positive, default=12)
    parser.add_argument("--until", type=date.fromisoformat, help="last column to show")
    return parser.parse_args(argv)


def header(period: MatrixPeriod, granularity: str) -> str:
    start = period.start
    week = start.isocalendar()
    label = {"day": f"{start}", "week": f"{week.year}-W{week.week:02}", "month": f"{start:%Y-%m}",
             "quarter": f"{start.year}-Q{(start.month + 2) // 3}", "year": f"{start.year}"}[granularity]
    return label + ("*" if period.partial else "")


def cell(value: Decimal | None, scale: int) -> str:
    if value is None:
        return "-"
    shown = (value / scale).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return f"{abs(shown) if shown == 0 else shown:f}"


def render(matrix: Matrix) -> str:
    table = [["", *(header(period, matrix.granularity) for period in matrix.periods)]]
    for row in matrix.rows:
        scale = SCALES.get(row.key, 1)
        label = f"{row.label} (millions)" if scale > 1 else row.label + UNIT_MARKS.get(row.unit, "")
        starred = [mark is not None and mark.is_new for mark in row.marks] or [False] * len(row.values)
        table.append([label, *(cell(value, scale) + ("*" if new else "") for value, new in zip(row.values, starred))])
    widths = [max(len(line[column]) for line in table) for column in range(len(table[0]))]
    lines = (line[0].ljust(widths[0]) + "".join(f"  {cell:>{width}}" for cell, width in zip(line[1:], widths[1:]))
             for line in table)
    return "\n".join([f"{matrix.ticker}, {matrix.granularity}", *lines])


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not os.environ.get("DATABASE_URL"):
        print("missing environment variable: DATABASE_URL", file=sys.stderr)
        return 2
    try:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            matrix = build_matrix(conn, args.ticker, args.granularity, args.periods, args.until, date.today(),
                                  with_fundamentals=True)
    except NoPrices as error:
        print(error, file=sys.stderr)
        return 1
    except (psycopg.errors.UndefinedFunction, psycopg.errors.UndefinedTable):
        print("the database schema is out of date: run dbmate up", file=sys.stderr)
        return 1
    except psycopg.OperationalError as error:
        # The message can echo parts of the URL, password included.
        print(f"cannot connect to the database ({type(error).__name__}): check DATABASE_URL", file=sys.stderr)
        return 1
    print(render(matrix))
    for warning in matrix.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
