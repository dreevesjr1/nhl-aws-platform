import time

class RateLimiter:
    def __init__(self, min_interval=1.0, clock=None, sleep=None):
        self.min_interval = min_interval
        self._clock = clock or time.monotonic
        self._sleep = sleep or time.sleep
        self._last = None

    def wait(self):
        now = self._clock()
        if self._last is not None:
            delay = self._last + self.min_interval - now
            if delay > 0:
                self._sleep(delay)
        self._last = self._clock()