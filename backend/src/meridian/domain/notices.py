from pydantic_core import core_schema

MESSAGES = {
    "benchmark_untracked": "{ticker} is not tracked: run market add {ticker}",
    "benchmark_gaps": "{ticker} lacks closes on some dates: run market refresh",
    "series_missing": "no data for {series}: run python -m meridian.ingest {series}",
    "series_stale": "{series} stops at {last}: run python -m meridian.ingest {series}",
    "asset_untracked": "no prices for {ticker}: run python -m meridian.market add {ticker}",
    "no_prices_until": "no prices for {ticker} up to {until}",
    "no_prices_between": "no prices for {ticker} between {from} and {to}",
}


class Notice(str):
    # An English message for the command line that keeps its code and parameters, for a screen to translate.
    code: str
    params: dict[str, str]

    def __new__(cls, code: str, **params: object) -> "Notice":
        texts = {name: str(value) for name, value in params.items()}
        notice = super().__new__(cls, MESSAGES[code].format(**texts))
        notice.code, notice.params = code, texts
        return notice

    @classmethod
    def __get_pydantic_core_schema__(cls, source, handler) -> core_schema.CoreSchema:
        return core_schema.is_instance_schema(cls)
