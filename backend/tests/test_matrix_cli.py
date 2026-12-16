from contextlib import nullcontext
from datetime import date
from decimal import Decimal

import pytest

from meridian import matrix as cli
from meridian.domain.models import Matrix, MatrixPeriod, MatrixRow
from meridian.matrix import main, parse_args, render
from meridian.timeline.service import NoPrices

PERIOD = MatrixPeriod(start=date(2025, 10, 1), end=date(2025, 12, 31), partial=True)
SAMPLE = Matrix(
    ticker="ZZA", granularity="quarter", periods=(PERIOD,), warnings=("run market refresh",),
    rows=(MatrixRow(key="volume", label="Volume ajusté", unit="shares", values=(Decimal("12340000"),)),
          MatrixRow(key="close", label="Clôture ajustée", unit="usd", values=(None,))))


def test_render_marks_partial_periods_and_missing_values():
    lines = render(SAMPLE).splitlines()
    assert lines[0] == "ZZA, quarter" and lines[1].endswith("2025-Q4*")
    assert lines[2].endswith("12.34") and lines[3].endswith("-")
    assert "Volume ajusté (millions)" in lines[2]


@pytest.mark.parametrize("periods", ["0", "-3"])
def test_periods_must_be_positive(periods):
    with pytest.raises(SystemExit):
        parse_args(["ZZA", "--periods", periods])


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused")
    monkeypatch.setattr(cli.psycopg, "connect", lambda dsn: nullcontext())

    def run_with(argv, outcome):
        def fake_build(conn, *args):
            if isinstance(outcome, Exception):
                raise outcome
            return outcome

        monkeypatch.setattr(cli, "build_matrix", fake_build)
        return main(argv)

    return run_with


def test_the_matrix_and_its_warnings_are_printed(run, capsys):
    assert run(["ZZA"], SAMPLE) == 0
    output = capsys.readouterr()
    assert "Clôture ajustée" in output.out and "warning: run market refresh" in output.err


def test_nothing_to_show_exits_with_a_message(run, capsys):
    assert run(["NOPE"], NoPrices("no prices for NOPE")) == 1
    assert "no prices for NOPE" in capsys.readouterr().err


def test_a_missing_database_url_is_reported(run, monkeypatch, capsys):
    monkeypatch.delenv("DATABASE_URL")
    assert main(["ZZA"]) == 2
    assert "DATABASE_URL" in capsys.readouterr().err
