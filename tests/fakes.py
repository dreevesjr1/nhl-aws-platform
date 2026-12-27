class FakeResponse:

    def __init__(self, status_code=200, body=None, headers=None):
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self._body = body
        self.headers = headers or {}

    def json(self):
        if self._body is None:
            raise ValueError("No JSON body")
        return self._body

class FakeSession:

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.closed =False

    def get(self, url, timeout=None):
        self.calls.append({"url": url, "timeout": timeout})
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    def close(self):
        self.closed = True

class FakeClock:
    def __init__(self, start=100.0):
        self.now = start
        self.sleeps = []

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds

    def advance(self, seconds):
        self.now += seconds