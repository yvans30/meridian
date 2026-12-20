import json
from pathlib import Path

import httpx
import pytest

from meridian.domain.models import FetchRequest
from meridian.providers.edgar import EdgarClient, EdgarError, EdgarProvider

NFLX = json.loads((Path(__file__).parent / "fixtures" / "edgar_nflx.json").read_text())
AGENT = "Test agent test@example.invalid"


def client_for(handler):
    return EdgarClient(AGENT, httpx.Client(transport=httpx.MockTransport(handler)))


def test_the_provider_returns_the_normalized_records_and_sends_the_user_agent():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=NFLX)

    provider = EdgarProvider(client_for(handler), cik=1065280)
    records = list(provider.fetch(FetchRequest(ticker="NFLX")))
    assert len(records) > 50 and provider.missing == ()
    assert seen[0].url.path == "/api/xbrl/companyfacts/CIK0001065280.json"
    assert seen[0].headers["user-agent"] == AGENT


@pytest.mark.parametrize("status", [404, 429, 500])
def test_an_http_error_is_reported_without_the_user_agent(status):
    provider = EdgarProvider(client_for(lambda request: httpx.Response(status)), cik=1)
    with pytest.raises(EdgarError) as error:
        list(provider.fetch(FetchRequest(ticker="NFLX")))
    assert str(status) in str(error.value) and AGENT not in str(error.value)


def test_a_network_failure_becomes_an_edgar_error():
    def handler(request):
        raise httpx.ConnectError("down", request=request)

    with pytest.raises(EdgarError, match="ConnectError"):
        EdgarClient(AGENT, httpx.Client(transport=httpx.MockTransport(handler))).submissions(1)


def test_the_ticker_index_maps_tickers_to_ciks():
    payload = {"0": {"cik_str": 1065280, "ticker": "NFLX", "title": "NETFLIX INC"},
               "1": {"cik_str": 1652044, "ticker": "GOOG", "title": "Alphabet Inc."}}
    seen = []

    def handler(request):
        seen.append(request.url.host)
        return httpx.Response(200, json=payload)

    assert client_for(handler).ticker_index() == {"NFLX": 1065280, "GOOG": 1652044}
    assert seen == ["www.sec.gov"]
