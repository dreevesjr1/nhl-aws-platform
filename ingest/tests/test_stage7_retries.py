import pytest
import requests

from nhl_client import NHLClient, NHLAPIError
from ingest.rate_limiter import  RateLimiter
from fakes import FakeResponse, FakeSession, FakeClock

def make_client(responses, **settings):
    clock = FakeClock()
    limiter = RateLimiter(clock=clock.time, sleep= clock.sleep)
    session = FakeSession(responses)
    client = NHLClient(session=session, rate_limiter=limiter, sleep=clock.sleep, jitter=lambda: 1.0, **settings)
    return client, session, clock

def test_recovers_after_one_failure():
    client, session, clock = make_client([
        FakeResponse(503),
        FakeResponse(200,{"standings": ["WPG"]}),
    ])

    teams = client.get_standings()

    assert teams == ["WPG"]
    assert len(session.calls) == 2
    assert clock.sleeps == [1.0]

def test_backoff_doubles_each_time():
    client, session, clock = make_client([
        FakeResponse(500),
        FakeResponse(500),
        FakeResponse(500),
        FakeResponse(200, {"standings": []}),
    ])

    client.get_standings()

    assert len(session.calls) == 4
    assert clock.sleeps == [1.0, 2.0, 4.0]

def test_gives_up_after_max_retries():
    client, session, clock = make_client([FakeResponse(500)] * 4, max_retries =3)

    with pytest.raises(NHLAPIError) as excinfo:
        client.get_standings()

    assert excinfo.value.status == 500
    assert len(session.calls) == 4
    assert clock.sleeps == [1.0, 2.0, 4.0]

def test_404_is_not_retried():
    client, session, clock = make_client([FakeResponse(404)])

    with pytest.raises(NHLAPIError):
        client.get_boxscore(999)

    assert len(session.calls) == 1
    assert clock.sleeps == []

def test_429_is_retried():
    client, session, clock = make_client([
        FakeResponse(429),
        FakeResponse(200, {"standings": []})
    ])

    client.get_standings()

    assert len(session.calls) == 2

def test_connection_error_is_retried():
    client, session, clock = make_client([
        requests.ConnectionError("network down"),
        FakeResponse(200, {"standings": []})
    ])

    client.get_standings()

    assert len(session.calls) == 2

def test_bad_json_is_retried():
    client, session, clock = make_client([FakeResponse(200, None),
                                          FakeResponse(200, {"standings": []})], backoff_max = 5.0)

    client.get_standings()

    assert len(session.calls) == 2

def test_backoff_is_capped():
    client, session, clock = make_client([FakeResponse(503)] * 5
                                         + [FakeResponse(200, {"standings": []})],
                                         backoff_max = 5)

    client.get_standings()

    assert clock.sleeps == [1.0, 2.0, 4.0, 5.0, 5.0]

def test_max_retries_zero_means_one_attempt():
    client, session, clock = make_client([FakeResponse(500)], max_retries=0)

    with pytest.raises(NHLAPIError):
        client.get_standings()

    assert len(session.calls) == 1