from datetime import date

from requests import session

from nhl_client import NHLClient
from fake_server import FakeResponse, FakeSession

FAKE_STANDINGS = {
    "standings": [
        {"teamAbbrev": {"default": "WPG"}, "points": 40},
        {"teamAbbrev": {"default": "TOR"}, "points": 38},
    ]
}

def make_client(body):
    session = FakeSession([FakeResponse(200, body)])
    return NHLClient(session=session), session

def test_standings_without_date_requests_now():
    client, session = make_client(FAKE_STANDINGS)
    client.get_standings()
    assert session.calls[0]["url"] == "https://api-web.nhle.com/v1/standings/now"

def test_standings_with_date_requests_that_date():
    client, session = make_client(FAKE_STANDINGS)
    client.get_standings("2026-11-27")
    assert session.calls[0]["url"] == "https://api-web.nhle.com/v1/standings/2026-11-27"

def test_standings_accepts_a_date_object():
    client, session = make_client(FAKE_STANDINGS)
    client.get_standings(date(2026,11,27))
    assert session.calls[0]["url"].endswith("/standings/2026-11-27")

def test_standings_returns_the_list_of_teams():
    client, session = make_client(FAKE_STANDINGS)
    teams = client.get_standings()

    assert len(teams) == 2
    assert teams[0]["teamAbbrev"]["default"] == "WPG"

def test_standings_missing_key_returns_empty_list():
    client, session = make_client({})
    teams = client.get_standings()
    assert teams == []