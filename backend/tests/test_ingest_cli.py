from datetime import date

from meridian.ingest import main, parse_args


def test_parse_args_reads_ticker_and_optional_dates():
    args = parse_args(["US_GDP", "--start", "2020-01-01"])
    assert (args.ticker, args.start, args.end) == ("US_GDP", date(2020, 1, 1), None)


def test_main_reports_a_missing_environment_variable(monkeypatch, capsys):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("FRED_API_KEY", "key")
    assert main(["US_GDP"]) == 2
    assert "missing environment variable: DATABASE_URL" in capsys.readouterr().err
