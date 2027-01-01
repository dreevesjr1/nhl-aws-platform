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

class FakeS3:
    def __init__(self, page_size=1000):
        self.objects = {}
        self.put_calls = []
        self.List_calls = []
        self.page_size = page_size

    def put_object(self, Bucket, Key, Body, ContentType=None):
        self.put_calls.append({"Bucket": Bucket, "Key": Key, "ContentType": ContentType})
        self.objects[(Bucket, Key)] = Body

    def list_objects_v2(self, Bucket, Prefix="", **kwargs):
        self.list_calls.append({"Bucket": Bucket, "Prefix": Prefix, **kwargs})
        keys = sorted(k for(b, k) in self.objects if b == Bucket and k.startswith(Prefix))
        start = int(kwargs.get("ContinuationToken", 0))
        page = keys[start: start + self.page_size]
        response = {"KeyCount": len(page), "IsTruncated": False}
        if page:
            response["Contents"] = [{"Key": k} for k in page]
        if start + self.page_size < len(keys):
            response["IsTruncated"] = True
            response["NextContinuationToken"] = str(start + self.page_size)
        return response

class FakeNHL:
    def __init__(self, schedule, broken_games=()):
        self.schedule = schedule
        self.broken_games = set(broken_games)
        self.boxscore_requests = []

    def get_schedule(self, day):
        return self.schedule.get(str(day), [])

    def iter_boxscores(self, game_ids, skip_errors=False):
        for game_id in game_ids:
            self.boxscore_requests.append(game_id)
            if game_id in self.broken_games:
                continue
            yield game_id, {"id": game_id}