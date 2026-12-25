from contextlib import nullcontext
from datetime import date
from decimal import Decimal

import psycopg
import pytest

from meridian import matrix as cli
from meridian.domain.models import CellMark, Matrix, MatrixPeriod, MatrixRow
from meridian.matrix import main, parse_args, render
from meridian.domain.notices import Notice
from meridian.timeline.service import NoPrices

PERIOD = MatrixPeriod(start=date(2025, 10, 1), end=date(2025, 12, 31), partial=True)
SAMPLE = Matrix(
    ticker="ZZA", granularity="quarter", periods=(PERIOD,), warnings=(Notice("benchmark_gaps", ticker="SPY"),),
    rows=(MatrixRow(key="volume", label="Volume ajusté", description="d", unit="shares", values=(Decimal("12340000"),)),
          MatrixRow(key="close", label="Clôture ajustée", description="d", unit="usd", values=(None,)),
          MatrixRow(key="return", label="Rendement", description="d", unit="percent", values=(Decimal("1"),)),
          MatrixRow(key="spread", label="Écart au S&P 500", description="d", unit="points", values=(Decimal("2"),))))


def test_render_marks_partial_periods_and_missing_values():
    lines = render(SAMPLE).splitlines()
    assert lines[0] == "ZZA, quarter" and lines[1].endswith("2025-Q4*")
    assert lines[2].endswith("12.34") and lines[3].endswith("-")
    assert "Volume ajusté (millions)" in lines[2]


def test_render_shows_the_unit_of_percentages_and_points_only():
    labels = [line[:line.index("  ")] for line in render(SAMPLE).splitlines()[2:]]
    assert labels == ["Volume ajusté (millions)", "Clôture ajustée", "Rendement %", "Écart au S&P 500 pts"]


@pytest.mark.parametrize("periods", ["0", "-3"])
def test_periods_must_be_positive(periods):
    with pytest.raises(SystemExit):
        parse_args(["ZZA", "--periods", periods])


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")
    monkeypatch.setattr(cli.psycopg, "connect", lambda dsn: nullcontext())

    seen = {}

    def run_with(argv, outcome):
        def fake_build(conn, *args, **kwargs):
            seen.update(kwargs)
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        monkeypatch.setattr(cli, "build_matrix", fake_build)
        run_with.seen = seen
        return main(argv)

    return run_with


def test_the_matrix_and_its_warnings_are_printed(run, capsys):
    assert run(["ZZA"], SAMPLE) == 0
    output = capsys.readouterr()
    assert "Clôture ajustée" in output.out
    assert "warning: SPY lacks closes on some dates: run market refresh" in output.err


def test_nothing_to_show_exits_with_a_message(run, capsys):
    assert run(["NOPE"], NoPrices("asset_untracked", ticker="NOPE")) == 1
    assert "no prices for NOPE" in capsys.readouterr().err


def test_a_missing_database_url_is_reported(run, monkeypatch, capsys):
    monkeypatch.delenv("DATABASE_URL")
    assert main(["ZZA"]) == 2
    assert "DATABASE_URL" in capsys.readouterr().err


@pytest.mark.parametrize("value, shown", [("111.885", "111.89"), ("-0.004", "0.00"), ("-2.345", "-2.35")])
def test_numbers_round_half_up_without_a_negative_zero(value, shown):
    row = MatrixRow(key="close", label="X", description="d", unit="usd", values=(Decimal(value),))
    sample = SAMPLE.model_copy(update={"rows": (row,)})
    assert render(sample).splitlines()[-1].split()[-1] == shown


def test_a_database_without_its_migrations_is_explained(run, capsys):
    assert run(["ZZA"], psycopg.errors.UndefinedFunction("function matrix_periods does not exist")) == 1
    assert "dbmate up" in capsys.readouterr().err


def test_the_command_asks_for_the_fundamental_rows(run):
    run(["ZZA"], SAMPLE)
    assert run.seen == {"with_fundamentals": True}


def fundamental_matrix():
    periods = (MatrixPeriod(start=date(2025, 12, 1), end=date(2025, 12, 31), partial=False),
               MatrixPeriod(start=date(2026, 1, 1), end=date(2026, 1, 31), partial=False))
    new, carried = (CellMark(label="T4 2025", published_at=date(2026, 1, 23), is_new=True),
                    CellMark(label="T3 2025", published_at=date(2025, 10, 22), is_new=False))
    return Matrix(ticker="NFLX", granularity="month", periods=periods, rows=(
        MatrixRow(key="revenue", label="Revenu", description="d", unit="usd",
                  values=(Decimal("11510307000"), Decimal("12050762000")), marks=(carried, new)),
        MatrixRow(key="eps_diluted", label="Résultat par action", description="d", unit="usd",
                  values=(Decimal("0.6"), Decimal("0.3")), marks=(carried, carried)),
        MatrixRow(key="revenue_yoy", label="Revenu, sur un an", description="d", unit="percent",
                  values=(None, Decimal("17.6")), marks=(None, new))))


def test_a_new_publication_is_starred_and_amounts_are_in_millions():
    lines = {line.split("  ")[0]: line.split() for line in render(fundamental_matrix()).splitlines()[2:]}
    assert lines["Revenu (millions)"][-2:] == ["11510.31", "12050.76*"]
    assert lines["Résultat par action"][-2:] == ["0.60", "0.30"]
    assert lines["Revenu, sur un an %"][-2:] == ["-", "17.60*"]
