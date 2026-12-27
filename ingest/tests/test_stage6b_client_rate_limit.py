import time

from requests import session

from nhl_client import NHLClient
from rate_limiter import RateLimiter
from fakes import FakeResponse, FakeSession, FakeClock

def make_client(responses):
    clock = FakeClock()
    limiter = RateLimiter(clock=clock.time, sleep=clock.sleep)
    session = FakeSession(responses)
    client = NHLClient(session=session, rate_limiter=limiter, max_retries=0)
    return client, session, clock

def test_client_waits_between_requests():
    client, session, clock = make_client([
        FakeResponse(200,{"id": 1}),
        FakeResponse(200, {"id": 2}),
        FakeResponse(200, {"id": 3}),
    ])

    client.get_boxscores([1,2,3])

    assert len(session.calls) == 3
    assert clock.sleeps == [1.0, 1.0]

def test_failed_requests_count_toward_the_limit():
    client, session, clock = make_client([
        FakeResponse(500),
        FakeResponse(200, {"id": 2}),
    ])
    client.get_boxscores([1,2], skip_errors=True)

    assert clock.sleeps == [1.0]

def test_default_client_limits_to_one_request_per_second():
    client = NHLClient(session=FakeSession([]))

    assert isinstance(client._limiter, RateLimiter)
    assert client._limiter.min_interval == 1.0

def test_fixture_makes_real_sleep_instant():
    start = time.monotonic()

    time.sleep(5)

    assert time.monotonic() - start < 0.5