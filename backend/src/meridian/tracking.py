import os
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager

import httpx
import psycopg

from meridian import ingest_edgar
from meridian.providers.edgar import EdgarClient
from meridian.providers.massive import MassiveProvider
from meridian.timeline.service import BENCHMARK
from meridian.wiring import build_price_service

TICKER = re.compile(r"[A-Z][A-Z0-9.-]{0,9}")
LOCK = "select pg_try_advisory_xact_lock(hashtext('meridian-tracking'))"


class SourceUnavailable(Exception):
    def __init__(self, source: str):
        self.source = source
        super().__init__(f"{source} is unavailable")


class NoSessions(Exception):
    pass


class TrackingRefused(Exception):
    def __init__(self, code: str, status: int, detail: str):
        self.code, self.status = code, status
        super().__init__(detail)


# The sources behind tracking a stock: prices now, SEC filings later on a connection of their own.
class Tracker:
    def add_prices(self, conn: psycopg.Connection, ticker: str) -> None:
        key = os.environ.get("MASSIVE_API_KEY")
        if not key:
            raise SourceUnavailable("massive")
        with httpx.Client(timeout=30) as client:
            try:
                build_price_service(conn, MassiveProvider(key, client)).add(ticker)
            except httpx.HTTPError as error:
                raise SourceUnavailable("massive") from error

    @contextmanager
    def connection(self) -> Iterator[psycopg.Connection]:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            yield conn

    def ingest_fundamentals(self, conn: psycopg.Connection, ticker: str) -> int:
        agent = os.environ.get("SEC_USER_AGENT")
        return ingest_edgar.run(conn, ticker, EdgarClient(agent)) if agent else 1


def valid_ticker(ticker: str) -> str:
    ticker = ticker.strip().upper()
    if not TICKER.fullmatch(ticker):
        raise ValueError("a ticker is a letter then up to 9 letters, digits, dots or dashes")
    return ticker


# Starts or resumes tracking; tells whether the stock was not tracked before.
def track(conn: psycopg.Connection, ticker: str, add_prices: Callable[[psycopg.Connection, str], None]) -> bool:
    if not conn.execute(LOCK).fetchone()[0]:
        raise TrackingRefused("sync_in_progress", 409, "another stock is being added")
    found = conn.execute(
        "select a.tracked and exists (select 1 from prices where asset_id = a.id) from assets a where a.ticker = %s",
        [ticker]).fetchone()
    if found and found[0]:
        return False
    conn.execute("update assets set tracked = true where ticker = %s", [ticker])
    add_prices(conn, ticker)
    if conn.execute("select 1 from prices p join assets a on a.id = p.asset_id where a.ticker = %s limit 1",
                    [ticker]).fetchone() is None:
        raise NoSessions(ticker)
    return True


def untrack(conn: psycopg.Connection, ticker: str) -> None:
    if ticker == BENCHMARK:
        raise TrackingRefused("asset_protected", 409, f"{ticker} is the market benchmark")
    if conn.execute("update assets set tracked = false where ticker = %s and tracked returning id",
                    [ticker]).fetchone() is None:
        raise TrackingRefused("not_tracked", 404, f"{ticker} is not tracked")


def asset_type(conn: psycopg.Connection, ticker: str) -> str:
    return conn.execute("select asset_type from assets where ticker = %s", [ticker]).fetchone()[0]


def set_fundamentals(conn: psycopg.Connection, ticker: str, state: str) -> None:
    conn.execute(
        "insert into asset_sync (asset_id, fundamentals) select id, %s from assets where ticker = %s "
        "on conflict (asset_id) do update set fundamentals = excluded.fundamentals, updated_at = now()",
        [state, ticker])


def fundamentals_state(conn: psycopg.Connection, ticker: str) -> str | None:
    found = conn.execute(
        "select case when s.fundamentals = 'pending' and s.updated_at < now() - interval '15 minutes' then 'failed' "
        "else s.fundamentals end from asset_sync s join assets a on a.id = s.asset_id where a.ticker = %s",
        [ticker]).fetchone()
    return found[0] if found else None


def load_fundamentals(tracker: Tracker, ticker: str) -> None:
    with tracker.connection() as conn:
        try:
            code = tracker.ingest_fundamentals(conn, ticker)
        except Exception:  # the nightly refresh tries again; the screen shows the failure meanwhile
            code = 1
        set_fundamentals(conn, ticker, "done" if code == 0 else "failed")
