import types

from requests import session

from nhl_client import NHLClient
from tests.fake_server import FakeResponse, FakeSession

def test_boxscore_requests_correct_url():
    session = FakeSession([FakeResponse(200,{"id": 2026020400})])
    client = NHLClient(session=session)
    client.get_boxscore(2026020400)
    assert session.calls[0]["url"] == "https://api-web.nhle.com/v1/gamecenter/2026020400/boxscore"

def test_boxscore_returns_the_json():
    box = {"id": 2026020400, "homeTeam": {"abbrev": "TOR", "score": 3}}
    session = FakeSession([FakeResponse(200, box)])
    client = NHLClient(session=session)
    result = client.get_boxscore(2026020400)
    assert result == box

def test_iter_boxscores_one_request_per_game_in_order():
    session = FakeSession([
        FakeResponse(200, {"id": 1}),
        FakeResponse(200, {"id": 2}),
        FakeResponse(200, {"id": 3})
    ])
    client = NHLClient(session=session)
    results = list(client.iter_boxscores([1, 2, 3]))

    assert len(session.calls) == 3
    assert [game_id for game_id, box in results] == [1,2,3]
    assert [box["id"] for game_id, box in results] == [1,2,3]

def test_iter_boxscores_with_no_games_makes_no_requests():
    session = FakeSession([])
    client = NHLClient(session=session)
    results = list(client.iter_boxscores([]))

    assert results == []
    assert session.calls == []

def test_iter_boxscores_is_lazy():
    session = FakeSession([FakeResponse(200, {"id":1}), FakeResponse(200, {"id":2})])
    client = NHLClient(session=session)

    gen = client.iter_boxscores([1,2])
    assert isinstance(gen, types.GeneratorType)
    assert len(session.calls) == 0

    first = next(gen)
    assert first == (1, {"id": 1})
    assert len(session.calls) == 1

def test_get_boxscores_returns_dict_keyed_by_game_id():
    session = FakeSession([FakeResponse(200, {"id":1}), FakeResponse(200, {"id":2})])
    client = NHLClient(session=session)
    boxes = client.get_boxscores([1,2])
    assert boxes == {1: {"id":1}, 2: {"id":2}}
