import requests

from rate_limiter import RateLimiter
from datetime import date

BASE_URL = "https://api-web.nhle.com/v1"

class NHLAPIError(Exception):
    def __init__(self, message, status=None, url=None):
        super().__init__(message)
        self.status = status
        self.url = url

class NHLClient:
    def __init__(self, base_url=BASE_URL, timeout=15.0, session=None, rate_limiter=None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()
        self._limiter = rate_limiter or RateLimiter()

    def _get(self, path):
        url = f"{self.base_url}{path}"
        self._limiter.wait()
        try:
            resp = self._session.get(url, timeout=self.timeout)
        except (requests.ConnectionError, requests.Timeout) as exc:
            raise NHLAPIError(f"Could not reach {url}: {exc}", url=url) from exc

        if not resp.ok:
            raise NHLAPIError(f"HTTP {resp.status_code} for {url}", resp.status_code, url)

        try:
            return resp.json()
        except ValueError as exc:
            raise NHLAPIError(f"Invalid JSON from {url}", resp.status_code, url) from exc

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