import os
import re
from collections.abc import Iterator
from datetime import date
from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BeforeValidator

from meridian.api.schemas import AssetOut, AssetRef, ErrorOut, Granularity, MatrixOut, SummaryOut
from meridian.sql_loader import load_sql
from meridian.timeline.service import NoPrices, build_matrix
from meridian.timeline.summary import build_summary

UNAVAILABLE = {code: {"model": ErrorOut} for code in (500, 503)}
ERRORS = {code: {"model": ErrorOut} for code in (404, 422, 500, 503)}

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


IsoDate = Annotated[date, BeforeValidator(year_month_day)]
Conn = Annotated[psycopg.Connection, Depends(get_conn)]
Today = Annotated[date, Depends(get_today)]


def error(status: int, detail: str) -> JSONResponse:
    return JSONResponse({"detail": detail}, status_code=status)


@app.exception_handler(RequestValidationError)
def invalid_request(request: Request, exception: RequestValidationError) -> JSONResponse:
    return error(422, "; ".join(f"invalid parameter {e['loc'][-1]}: {e['msg']}" for e in exception.errors()))


@app.exception_handler(NoPrices)
def no_prices(request: Request, exception: NoPrices) -> JSONResponse:
    return error(404, str(exception))


@app.exception_handler(psycopg.OperationalError)
def database_unavailable(request: Request, exception: psycopg.OperationalError) -> JSONResponse:
    # The message can echo parts of the URL, password included.
    return error(503, "database unavailable")


@app.exception_handler(Exception)
def unexpected_failure(request: Request, exception: Exception) -> JSONResponse:
    return error(500, "internal error")


def asset_ref(conn: psycopg.Connection, ticker: str) -> AssetRef:
    name, currency = conn.execute("select name, currency from assets where ticker = %s", [ticker]).fetchone()
    return AssetRef(ticker=ticker, name=name, currency=currency)


@app.get("/assets", response_model=list[AssetOut], responses=UNAVAILABLE)
def assets(conn: Conn):
    fields = ("ticker", "name", "type", "currency", "first_session", "last_session")
    return [dict(zip(fields, found)) for found in conn.execute(load_sql("tracked_assets")).fetchall()]


@app.get("/assets/{ticker}/matrix", response_model=MatrixOut, responses=ERRORS)
def matrix(
    ticker: str, conn: Conn, today: Today, granularity: Granularity = "month",
    periods: Annotated[int, Query(ge=1, le=10000)] = 12, until: IsoDate | None = None,
):
    built = build_matrix(conn, ticker, granularity, periods, until, today, with_fundamentals=True)
    content = built.model_dump(exclude={"ticker"})
    return {"asset": asset_ref(conn, built.ticker), **content}


@app.get("/assets/{ticker}/summary", response_model=SummaryOut, responses=ERRORS)
def summary(
    ticker: str, conn: Conn, today: Today, start: Annotated[IsoDate, Query(alias="from")],
    end: Annotated[IsoDate, Query(alias="to")],
):
    if start > end:
        raise HTTPException(422, "invalid parameter from: it is after to")
    built = build_summary(conn, ticker, start, end, today)
    return {"asset": asset_ref(conn, built.ticker), **built.model_dump(exclude={"ticker"})}
