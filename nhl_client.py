import logging
import random

import requests
import time

from rate_limiter import RateLimiter
from datetime import date

BASE_URL = "https://api-web.nhle.com/v1"
RETRYABLE_STATUS = {429,500,502,503,504}
log = logging.getLogger(__name__)

class NHLAPIError(Exception):
    def __init__(self, message, status=None, url=None, retryable=False):
        super().__init__(message)
        self.status = status
        self.url = url
        self.retryable = retryable

class NHLClient:
    def __init__(self, base_url=BASE_URL, timeout=15.0, session=None, rate_limiter=None,
                 max_retries=5, backoff_base=1.0, backoff_max=60.0, sleep=None, jitter=None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()
        self._limiter = rate_limiter or RateLimiter()
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
        self._sleep = sleep or time.sleep
        self._jitter = jitter or (lambda: random.uniform(0.5,1.0))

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
                log.warning("%s; retry %d/%d in %.1fs", exc, attempt + 1, self.max_retries, delay)
                self._sleep(delay)
                attempt += 1

    def _backoff(self, attempt):
        delay = min(self.backoff_max, self.backoff_base * 2 ** attempt)
        return delay * self._jitter()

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
                log.error("Skipping game %s; %s", game_id, exc)
                continue
            yield game_id, box

    def get_boxscores(self, game_ids, skip_errors=False):
        return dict(self.iter_boxscores(game_ids, skip_errors=skip_errors))

    def get_standings(self, day=None):
        if day is None:
            path = "/standings/now"
        else:
            path = f"/standings/{_date_str(day)}"
        data = self._get(path)
        return data.get("standings",[])

    def close(self):
        self._session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

def _date_str(day):
    if isinstance(day, date):
        return day.isoformat()
    return str(day)

if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    day = sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat()

    with NHLClient() as nhl:
        games = nhl.get_schedule(day)
        print(f"{len(games)} games on {day}")
        finished = [g["id"] for g in games if g.get("gameState") in ("OFF", "FINAL")]
        for game_id, box in nhl.iter_boxscores(finished, skip_errors=True):
            away, home = box.get("awayTeam", {}), box.get("homeTeam", {})
            print(f" {game_id}: {away.get('abbrev')} {away.get('score')} @ "
                  f"{home.get('abbrev')} {home.get('score')}")
        standings = nhl.get_standings(day)
        print(f"{len(standings)} teams in the standings")