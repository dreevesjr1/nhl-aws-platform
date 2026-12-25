import pytest

from rate_limiter import RateLimiter
from fakes import FakeClock

def make_limiter(min_interval = 1.0):
    clock = FakeClock()
    limiter = RateLimiter(min_interval, clock.time, clock.sleep)
    return limiter, clock

def test_first_call_does_not_wait():
    limiter, clock = make_limiter()

    limiter.wait()

    assert clock.sleeps == []

def est_second_call_right_away_waits_full_interval():
    limiter, clock = make_limiter()

    limiter.wait()
    limiter.wait()

    assert (clock.sleeps== [1.0])
#
def test_waits_only_for_the_time_remaining():
    limiter, clock = make_limiter()

    limiter.wait()
    clock.advance(0.3)
    limiter.wait()

    assert clock.sleeps == [pytest.approx(0.7)]

def test_no_wait_if_enough_time_has_passed():
    limiter, clock = make_limiter()

    limiter.wait()
    clock.advance(2.5)
    limiter.wait()

    assert clock.sleeps == []

def test_three_quick_calls_are_spaced_one_second_apart():
    limiter, clock = make_limiter()

    start = clock.time()
    limiter.wait()
    limiter.wait()
    limiter.wait()

    assert clock.sleeps == [1.0, 1.0]
    assert clock.time() - start == pytest.approx(2.0)

def test_custom_interval():
    limiter, clock = make_limiter(min_interval=0.5)

    limiter.wait()
    limiter.wait()
    
    assert clock.sleeps == [0.5]