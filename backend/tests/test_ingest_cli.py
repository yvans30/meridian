from datetime import date

from meridian.ingest import parse_args


def test_parse_args_reads_ticker_and_optional_dates():
    args = parse_args(["US_GDP", "--start", "2020-01-01"])
    assert (args.ticker, args.start, args.end) == ("US_GDP", date(2020, 1, 1), None)
