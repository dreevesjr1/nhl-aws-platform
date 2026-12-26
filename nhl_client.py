import requests
import time

from rate_limiter import RateLimiter
from datetime import date

BASE_URL = "https://api-web.nhle.com/v1"
RETRYABLE_STATUS = {429,500,502,503,504}

class NHLAPIError(Exception):
    def __init__(self, message, status=None, url=None, retryable=False):
        super().__init__(message)
        self.status = status
        self.url = url
        self.retryable = retryable

class NHLClient:
    def __init__(self, base_url=BASE_URL, timeout=15.0, session=None, rate_limiter=None,
                 max_retries =5, backoff_base=1.0, backoff_max=60.0, sleep=None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()
        self._limiter = rate_limiter or RateLimiter()
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
        self._sleep = sleep or time.sleep

    def _get_once(self, url):
        self._limiter.wait()
        try:
            resp = self._session.get(url, timeout=self.timeout)
        except (requests.ConnectionError, requests.Timeout) as exc:
            raise NHLAPIError(f"Could not reach {url}: {exc}", url=url, retryable=True) from exc

        if not resp.ok:
            raise NHLAPIError(f"HTTP {resp.status_code} for {url}",
                              resp.status_code,
                              url,
                              retryable=resp.status_code in RETRYABLE_STATUS)

        try:
            return resp.json()
        except ValueError as exc:
            raise NHLAPIError(f"Invalid JSON from {url}", resp.status_code, url, retryable=True) from exc

    def _get(self, path):
        url = f"{self.base_url}{path}"
        attempt = 0
        while True:
            try:
                return self._get_once(url)
            except NHLAPIError as exc:
                if not exc.retryable or attempt >= self.max_retries:
                    raise
                delay = self._backoff(attempt)
                print(f"{exc}; retry {attempt+1}/{self.max_retries} in {delay:.1f}s")
                self._sleep(delay)
                attempt += 1

    def _backoff(self, attempt):
        return min(self.backoff_max, self.backoff_base * 2 ** attempt)

    def get_schedule(self, day):
        day_str = _date_str(day)
        data = self._get(f"/schedule/{day_str}")
        for entry in data.get("gameWeek", []):
            if entry.get("date") == day_str:
                return entry.get("games", [])
        return []

    def get_boxscore(self, game_id):
        return self._get(f"/gamecenter/{game_id}/boxscore")

    def iter_boxscores(self, game_ids, skip_errors=False):
        for game_id in game_ids:
            try:
                box = self.get_boxscore(game_id)
            except NHLAPIError as exc:
                if not skip_errors:
                    raise
                print(f"Skipping game {game_id}: {exc}")
                continue
            yield game_id, box

    def get_boxscores(self, game_ids, skip_errors =False):
        return dict(self.iter_boxscores(game_ids, skip_errors=skip_errors))

    def get_standings(self, day=None):
        if day is None:
            path = "/standings/now"
        else:
            path = f"/standings/{_date_str(day)}"
        data = self._get(path)
        return data.get("standings",[])

def _date_str(day):
    if isinstance(day, date):
        return day.isoformat()
    return str(day)