from nhl_client import NHLClient
from fakes import FakeSession

def test_jitter_scales_the_backoff():
    client = NHLClient(session=FakeSession([]), jitter=lambda: 0.5)

    assert client._backoff(2) == 2.0

def test_default_jitter_stays_between_half_and_full_delay():
    client = NHLClient(session=FakeSession([]))

    delays = [client._backoff(2) for _ in range(200)]

    assert all(2.0 <= d <= 4.0 for d in delays)
    assert len(set(delays)) > 1