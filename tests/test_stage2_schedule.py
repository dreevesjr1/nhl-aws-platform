from datetime import date

from requests import session

from nhl_client import NHLClient
from tests.fake_server import FakeResponse, FakeSession

FAKE_WEEK = {
    "gameWeek": [
        {"date": "2026-11-26", "games": []},
        {"date": "2026-11-27", "games": [{"id": 101}, {"id": 102}]},
        {"date": "2026-11-28", "games": [{"id": 201}]}
    ]
}

def make_client(body):
    session = FakeSession([FakeResponse(200, body=body)])
    return NHLClient(session=session), session

def test_schedule_requests_correct_url():
    client, session = make_client(FAKE_WEEK)
    client.get_schedule("2026-11-27")
    assert session.calls[0]["url"] == "https://api-web.nhle.com/v1/schedule/2026-11-27"

def test_schedule_returns_only_that_days_games():
    client, session = make_client(FAKE_WEEK)
    games = client.get_schedule("2026-11-27")
    assert [ g["id"] for g in games] == [101, 102]

def test_schedule_day_with_no_games_returns_empty_list():
    client, session = make_client(FAKE_WEEK)
    games = client.get_schedule("2026-11-26")
    assert games == []

def test_schedule_date_not_in_response_returns_empty_list():
    client, session = make_client(FAKE_WEEK)
    games = client.get_schedule("2026-12-10")
    assert games == []

def test_schedule_missing_gameweek_returns_empty_list():
    client, session = make_client({})
    games = client.get_schedule("2026-11-27")
    assert games == []

def test_schedule_accepts_a_date_object():
    client, session = make_client(FAKE_WEEK)

    games = client.get_schedule(date(2026,11,28))

    assert [g["id"] for g in games] == [201]
    assert session.calls[0]["url"].endswith("/schedule/2026-11-28")