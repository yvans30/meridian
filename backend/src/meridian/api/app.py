import os
import re
from collections.abc import Iterator
from datetime import date
from typing import Annotated

import psycopg
from fastapi import BackgroundTasks, Depends, FastAPI, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BeforeValidator
from starlette.exceptions import HTTPException as StarletteHTTPException

from urllib.parse import urlsplit

from meridian.api.schemas import (
    AssetOut, AssetRef, ErrorOut, Granularity, MatrixOut, SummaryOut, SyncOut, TrackIn, TrackOut,
)
from meridian import tracking
from meridian.prices.service import UnknownTicker
from meridian.providers.base import UnsupportedAsset
from meridian.sql_loader import load_sql
from meridian.domain.notices import Notice
from meridian.timeline.service import NoPrices, build_matrix
from meridian.timeline.summary import build_summary

# Fixed here: Python names some statuses differently from one version to the next (422 Entity, then Content).
STATUS_TEXT = {403: "Forbidden", 404: "Not Found", 409: "Conflict", 422: "Unprocessable Content",
               500: "Internal Server Error", 503: "Service Unavailable"}


def errors(*codes: int) -> dict[int | str, dict]:
    return {code: {"model": ErrorOut, "description": STATUS_TEXT[code]} for code in codes}


UNAVAILABLE = errors(500, 503)
ERRORS = errors(404, 422, 500, 503)

app = FastAPI(title="Meridian timeline", version="1")


def get_conn() -> Iterator[psycopg.Connection]:
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        yield conn


def get_today() -> date:
    return date.today()


def year_month_day(value: str) -> str:
    # Pydantic would otherwise read a number as seconds since 1970.
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("expected YYYY-MM-DD")
    return value


def get_lang(response: Response, accept_language: Annotated[str | None, Header()] = None) -> str:
    tags = [part.split(";")[0].strip().lower()[:2] for part in (accept_language or "").split(",")]
    lang = next((tag for tag in tags if tag in ("fr", "en")), "fr")
    response.headers["Content-Language"] = lang
    response.headers["Vary"] = "Accept-Language"
    return lang


IsoDate = Annotated[date, BeforeValidator(year_month_day)]
AsOf = Annotated[IsoDate | None, Query(description="Known at this date: nothing published later shows")]
Lang = Annotated[str, Depends(get_lang)]
Conn = Annotated[psycopg.Connection, Depends(get_conn)]
Today = Annotated[date, Depends(get_today)]


def error(
    status: int, detail: str, code: str, params: dict[str, str] | None = None, headers: dict[str, str] | None = None
) -> JSONResponse:
    return JSONResponse({"detail": detail, "code": code, "params": params or {}}, status_code=status, headers=headers)


def warnings_out(warnings: tuple[Notice, ...]) -> list[dict]:
    return [{"code": notice.code, "params": notice.params, "message": str(notice)} for notice in warnings]


@app.exception_handler(RequestValidationError)
def invalid_request(request: Request, exception: RequestValidationError) -> JSONResponse:
    errors = exception.errors()
    detail = "; ".join(f"invalid parameter {e['loc'][-1]}: {e['msg']}" for e in errors)
    return error(422, detail, "invalid_parameter", {"name": str(errors[0]["loc"][-1])})


@app.exception_handler(tracking.TrackingRefused)
def refused(request: Request, exception: tracking.TrackingRefused) -> JSONResponse:
    return error(exception.status, str(exception), exception.code)


@app.exception_handler(StarletteHTTPException)
def http_error(request: Request, exception: StarletteHTTPException) -> JSONResponse:
    code = "not_found" if exception.status_code == 404 else "invalid_request"
    return error(exception.status_code, str(exception.detail), code, headers=exception.headers)


@app.exception_handler(NoPrices)
def no_prices(request: Request, exception: NoPrices) -> JSONResponse:
    return error(404, str(exception), exception.notice.code, exception.notice.params)


@app.exception_handler(psycopg.OperationalError)
def database_unavailable(request: Request, exception: psycopg.OperationalError) -> JSONResponse:
    # The message can echo parts of the URL, password included.
    return error(503, "database unavailable", "database_unavailable")


@app.exception_handler(Exception)
def unexpected_failure(request: Request, exception: Exception) -> JSONResponse:
    return error(500, "internal error", "internal_error")


def asset_ref(conn: psycopg.Connection, ticker: str) -> AssetRef:
    name, currency = conn.execute("select name, currency from assets where ticker = %s", [ticker]).fetchone()
    return AssetRef(ticker=ticker, name=name, currency=currency)


@app.get("/assets", response_model=list[AssetOut], responses=UNAVAILABLE)
def assets(conn: Conn):
    fields = ("ticker", "name", "type", "currency", "first_session", "last_session")
    return [dict(zip(fields, found)) for found in conn.execute(load_sql("tracked_assets")).fetchall()]


def get_tracker() -> tracking.Tracker:
    return tracking.Tracker()


# Writes come from this screen only: a page of another site, or one reached by DNS rebinding, sends its own Origin.
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def allowed_hosts() -> set[str]:
    extra = os.environ.get("MERIDIAN_ALLOWED_HOSTS", "")
    return LOCAL_HOSTS | {host.strip() for host in extra.split(",") if host.strip()}


def same_site(origin: Annotated[str | None, Header()] = None) -> None:
    if origin and urlsplit(origin).hostname not in allowed_hosts():
        raise tracking.TrackingRefused("forbidden_origin", 403, f"writes from {origin} are refused")


WRITE_ERRORS = errors(403, 404, 409, 422, 500, 503)


@app.post("/assets", response_model=TrackOut, status_code=201, responses=WRITE_ERRORS | {200: {"model": TrackOut}},
          dependencies=[Depends(same_site)])
def track(body: TrackIn, conn: Conn, background: BackgroundTasks, response: Response,
          tracker: Annotated[tracking.Tracker, Depends(get_tracker)]):
    # Committed before the filings load: they run on a connection of their own once the answer is sent.
    try:
        with conn.transaction():
            started = tracking.track(conn, body.ticker, tracker.add_prices)
            fund = tracking.asset_type(conn, body.ticker) == "ETF"
            if fund or started:
                tracking.set_fundamentals(conn, body.ticker, "none" if fund else "pending")
    except (UnknownTicker, UnsupportedAsset, tracking.NoSessions):
        return error(404, f"unknown ticker {body.ticker}", "unknown_ticker", {"ticker": body.ticker})
    except tracking.SourceUnavailable as unavailable:
        return error(503, str(unavailable), "source_unavailable", {"source": unavailable.source})
    if started and not fund:
        background.add_task(tracking.load_fundamentals, tracker, body.ticker)
    if not started:
        response.status_code = 200
    fields = ("ticker", "name", "type", "currency", "first_session", "last_session")
    listed = next(dict(zip(fields, found)) for found in conn.execute(load_sql("tracked_assets")).fetchall()
                  if found[0] == body.ticker)
    return {"asset": listed, "fundamentals": tracking.fundamentals_state(conn, body.ticker) or "done"}


@app.delete("/assets/{ticker}", status_code=204, responses=WRITE_ERRORS, dependencies=[Depends(same_site)])
def untrack(ticker: str, conn: Conn) -> None:
    tracking.untrack(conn, ticker.upper())


@app.get("/assets/{ticker}/sync", response_model=SyncOut, responses=ERRORS)
def sync(ticker: str, conn: Conn):
    return {"fundamentals": tracking.fundamentals_state(conn, ticker.upper())}


@app.get("/assets/{ticker}/matrix", response_model=MatrixOut, responses=ERRORS)
def matrix(
    ticker: str, conn: Conn, today: Today, lang: Lang, granularity: Granularity = "month",
    periods: Annotated[int, Query(ge=1, le=10000)] = 12, until: IsoDate | None = None,
    as_of: AsOf = None,
):
    known = min(as_of or today, today)
    end = min(until or known, known) if as_of else until
    built = build_matrix(conn, ticker, granularity, periods, end, known, with_fundamentals=True,
                         lang=lang)
    content = built.model_dump(exclude={"ticker", "warnings"})
    return {"asset": asset_ref(conn, built.ticker), **content, "warnings": warnings_out(built.warnings)}


@app.get("/assets/{ticker}/summary", response_model=SummaryOut, responses=ERRORS)
def summary(
    ticker: str, conn: Conn, today: Today, lang: Lang, start: Annotated[IsoDate, Query(alias="from")],
    end: Annotated[IsoDate, Query(alias="to")], as_of: AsOf = None,
):
    if start > end:
        return error(422, "invalid parameter from: it is after to", "range_reversed")
    built = build_summary(conn, ticker, start, end, min(as_of or today, today), lang)
    content = built.model_dump(exclude={"ticker", "warnings"})
    return {"asset": asset_ref(conn, built.ticker), **content, "warnings": warnings_out(built.warnings)}
