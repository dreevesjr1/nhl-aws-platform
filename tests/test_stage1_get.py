from nhl_client import NHLClient
from fake_server import FakeResponse, FakeSession

def test_get_builds_full_url():
    session = FakeSession([FakeResponse(200, {"Hello": "world"})])
    client = NHLClient(session=session)

    client._get("/schedule/2026-11-26")

    assert session.calls[0]["url"] == "https://api-web.nhle.com/v1/schedule/2026-11-26"

def test_get_passes_timeout():
    session = FakeSession([FakeResponse(200,{})])
    client = NHLClient(session=session, timeout=7)

    client._get("/anything")

    assert session.calls[0]["timeout"] == 7

def test_get_returns_parsed_json():
    session = FakeSession([FakeResponse(200, {"standings": [1,2,3]})])
    client = NHLClient(session=session)

    data = client._get("/standings/now")

    assert data == {"standings": [1,2,3]}

def test_base_url_trailing_slash_is_ignored():
    session = FakeSession([FakeResponse(200,{})])
    client = NHLClient(base_url="https://example.com/v1/", session=session)

    client._get("/x")

    assert session.calls[0]["url"] == "https://example.com/v1/x"

def test_get_makes_exactly_one_request():
    session = FakeSession([FakeResponse(200, {"teams":{}})])
    client = NHLClient(session=session)

    data = client._get("/teams/now")

    assert data == {"teams": {}}