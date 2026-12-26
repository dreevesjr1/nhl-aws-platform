import pytest
import requests

from nhl_client import NHLAPIError, NHLClient
from fakes import FakeResponse, FakeSession

def make_client(responses):
    session = FakeSession(responses)
    return NHLClient(session=session, max_retries=0), session

def test_404_raises_nhl_api_error():
    client, session = make_client([FakeResponse(404)])
    with pytest.raises(NHLAPIError):
        client.get_boxscore(999)

def test_error_remembers_status_and_url():
    client, session = make_client([FakeResponse(404)])
    with pytest.raises(NHLAPIError) as excinfo:
        client.get_boxscore(999)

    assert excinfo.value.status == 404
    assert excinfo.value.url == "https://api-web.nhle.com/v1/gamecenter/999/boxscore"

def test_500_raises_nhl_api_error():
    client, session = make_client([FakeResponse(500)])

    with pytest.raises(NHLAPIError) as excinfo:
        client.get_standings()

    assert excinfo.value.status == 500

def test_bad_json_raises_nhl_api_error():
    client, session = make_client([FakeResponse(200, None)])

    with pytest.raises(NHLAPIError):
        client.get_standings()

def test_connection_error_raises_nhl_api_error():
    client, session = make_client([requests.ConnectionError("network down")])

    with pytest.raises(NHLAPIError) as excinfo:
        client.get_standings()

    assert excinfo.value.status is None

def test_iter_boxscores_stops_error_by_default():
    client, session = make_client([
        FakeResponse(200, {"id": 1}),
        FakeResponse(404),
        FakeResponse(200,{"id": 3})
    ])

    with pytest.raises(NHLAPIError):
        list(client.iter_boxscores([1,2,3]))

    assert len(session.calls) == 2

def test_iter_boxscores_skip_errors_keeps_going():
    client, session = make_client([
        FakeResponse(200, {"id": 1}),
        FakeResponse(404),
        FakeResponse(200, {"id":3}),
    ])

    results = list(client.iter_boxscores([1,2,3], skip_errors=True))
    assert [game_id for game_id, box in results] == [1,3]
    assert len(session.calls) == 3

def test_get_boxscores_skip_errors():
    client, session = make_client([FakeResponse(500), FakeResponse(200, {"id": 2})])

    boxes = client.get_boxscores([1,2], skip_errors=True)

    assert boxes == {2: {"id": 2}}