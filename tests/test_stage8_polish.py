import logging
import pytest

from nhl_client import NHLClient, NHLAPIError
from rate_limiter import RateLimiter
from fakes import FakeResponse, FakeSession, FakeClock

def make_client(responses, **settings):
    clock = FakeClock()
    limiter = RateLimiter(clock=clock.time, sleep=clock.sleep)
    session = FakeSession(responses)
    client = NHLClient(session=session, rate_limiter=limiter, sleep=clock.sleep, **settings)
    return client, session

def test_retry_is_logged_as_warning(caplog):
    client, session = make_client([FakeResponse(200, {"standings": []})])

    with caplog.at_level(logging.WARNING):
        client.get_standings()

    assert caplog.records == []

def test_close_closes_the_session():
    client, session = make_client([])

    client.close()

    assert session.closed is True

def test_with_block_gives_back_the_client():
    client, session = make_client([])

    with client as nhl:
        assert nhl is client

def test_with_block_closes_session_at_the_end():
    client, session = make_client([FakeResponse(200, {"standings": []})])

    with client as nhl:
        nhl.get_standings()
        assert session.closed is False

    assert session.closed is True

def test_with_block_closes_session_even_after_an_error():
    client, session = make_client([FakeResponse(404)])

    with pytest.raises(NHLAPIError):
        with client as nhl:
            nhl.get_boxscore(999)

    assert session.closed is True