"""Client for the NHL public web API (https://api-web.nhle.com).

Fetches the schedule for a date, the boxscore for each game, and the standings.

- Rate limit: at most one request per second (configurable), shared by every
  call made through the same client, including retries.
- Retries: connection errors, timeouts, HTTP 429 and HTTP 5xx are retried with
  exponential backoff plus jitter. A Retry-After header is honoured when present.
  Other 4xx responses (e.g. 404 for an unknown game) fail immediately.

Example:
    from nhl_client import NHLClient

    with NHLClient() as nhl:
        games = nhl.get_schedule("2026-11-27")
        for game_id, box in nhl.iter_boxscores(g["id"] for g in games):
            ...
        standings = nhl.get_standings("2026-11-27")
"""

from __future__ import annotations

import logging
import random
import threading
import time
from datetime import date
from email.utils import parsedate_to_datetime
from typing import Any, Iterable, Iterator

import requests

log = logging.getLogger(__name__)

BASE_URL = "https://api-web.nhle.com/v1"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}

DateLike = str | date


class NHLAPIError(RuntimeError):
    """Raised when a request fails and will not be (or can no longer be) retried."""

    def __init__(self, message: str, status: int | None = None, url: str | None = None):
        super().__init__(message)
        self.status = status
        self.url = url


class RateLimiter:
    """Ensures at least `min_interval` seconds between consecutive requests."""

    def __init__(self, min_interval: float = 1.0):
        self.min_interval = min_interval
        self._lock = threading.Lock()
        self._last = float("-inf")

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delay = self._last + self.min_interval - now
            if delay > 0:
                time.sleep(delay)
            self._last = time.monotonic()


class NHLClient:
    def __init__(
        self,
        base_url: str = BASE_URL,
        min_interval: float = 1.0,
        max_retries: int = 5,
        backoff_base: float = 1.0,
        backoff_max: float = 60.0,
        timeout: float = 15.0,
        session: requests.Session | None = None,
    ):
        """
        Args:
            min_interval: minimum seconds between requests (1.0 = at most 1 req/s).
            max_retries: retries after the first attempt (total attempts = max_retries + 1).
            backoff_base: first backoff delay in seconds; doubles on each retry.
            backoff_max: cap on any single backoff delay.
            timeout: per-request timeout in seconds.
        """
        self.base_url = base_url.rstrip("/")
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
        self.timeout = timeout
        self._limiter = RateLimiter(min_interval)
        self._session = session or requests.Session()
        self._session.headers.setdefault("User-Agent", "nhl-aws-platform/0.1")
        self._session.headers.setdefault("Accept", "application/json")

    # ---- public API -------------------------------------------------------

    def get_schedule(self, day: DateLike) -> list[dict[str, Any]]:
        """Games scheduled on `day` (YYYY-MM-DD or a date).

        The API returns a whole week starting at `day`; only that day's games
        are returned here. Each game dict includes `id`, `gameType`,
        `gameState`, `startTimeUTC`, `homeTeam` and `awayTeam`.
        """
        day_str = _date_str(day)
        data = self._get(f"/schedule/{day_str}")
        for entry in data.get("gameWeek", []):
            if entry.get("date") == day_str:
                return entry.get("games", [])
        return []

    def get_boxscore(self, game_id: int | str) -> dict[str, Any]:
        """Boxscore for one game (team totals and per-player stats)."""
        return self._get(f"/gamecenter/{game_id}/boxscore")

    def iter_boxscores(
        self, game_ids: Iterable[int | str], skip_errors: bool = False
    ) -> Iterator[tuple[int | str, dict[str, Any]]]:
        """Yield (game_id, boxscore) for each game ID, one rate-limited request each.

        With skip_errors=True, a game that still fails after all retries is
        logged and skipped instead of stopping the loop.
        """
        for game_id in game_ids:
            try:
                box = self.get_boxscore(game_id)
            except NHLAPIError as exc:
                if not skip_errors:
                    raise
                log.error("Skipping boxscore for game %s: %s", game_id, exc)
                continue
            yield game_id, box

    def get_boxscores(self, game_ids: Iterable[int | str], skip_errors: bool = False) -> dict:
        """Boxscores keyed by game ID."""
        return dict(self.iter_boxscores(game_ids, skip_errors=skip_errors))

    def get_standings(self, day: DateLike | None = None) -> list[dict[str, Any]]:
        """League standings as of `day`, or current standings if `day` is None.

        Returns one dict per team (points, wins, losses, division, etc.).
        """
        path = f"/standings/{_date_str(day)}" if day else "/standings/now"
        return self._get(path).get("standings", [])

    # ---- plumbing ---------------------------------------------------------

    def _get(self, path: str) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        attempt = 0
        while True:
            self._limiter.wait()
            retry_after: float | None = None
            try:
                resp = self._session.get(url, timeout=self.timeout)
            except (requests.ConnectionError, requests.Timeout) as exc:
                error = NHLAPIError(f"{type(exc).__name__} for {url}: {exc}", url=url)
            else:
                if resp.ok:
                    try:
                        return resp.json()
                    except ValueError as exc:
                        # Truncated/garbled body: treat as transient.
                        error = NHLAPIError(f"Invalid JSON from {url}: {exc}", resp.status_code, url)
                elif resp.status_code in RETRYABLE_STATUS:
                    error = NHLAPIError(f"HTTP {resp.status_code} for {url}", resp.status_code, url)
                    retry_after = _parse_retry_after(resp.headers.get("Retry-After"))
                else:
                    raise NHLAPIError(f"HTTP {resp.status_code} for {url}", resp.status_code, url)

            if attempt >= self.max_retries:
                raise NHLAPIError(
                    f"Giving up after {attempt + 1} attempts: {error}", error.status, url
                ) from error

            delay = self._backoff(attempt, retry_after)
            log.warning("%s; retry %d/%d in %.1fs", error, attempt + 1, self.max_retries, delay)
            time.sleep(delay)
            attempt += 1

    def _backoff(self, attempt: int, retry_after: float | None) -> float:
        # Exponential backoff with "full jitter" between base and 2^attempt * base.
        exp = min(self.backoff_max, self.backoff_base * (2**attempt))
        delay = random.uniform(self.backoff_base, max(self.backoff_base, exp))
        if retry_after is not None:
            delay = max(delay, min(retry_after, self.backoff_max))
        return delay

    def close(self) -> None:
        self._session.close()

    def __enter__(self) -> "NHLClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def _date_str(day: DateLike) -> str:
    return day.isoformat() if isinstance(day, date) else str(day)


def _parse_retry_after(value: str | None) -> float | None:
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        return max(0.0, parsedate_to_datetime(value).timestamp() - time.time())
    except (TypeError, ValueError):
        return None


if __name__ == "__main__":
    import argparse
    import json

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="Fetch NHL schedule, boxscores and standings.")
    parser.add_argument("date", nargs="?", default=date.today().isoformat(), help="YYYY-MM-DD")
    args = parser.parse_args()

    with NHLClient() as nhl:
        games = nhl.get_schedule(args.date)
        print(f"{len(games)} games on {args.date}")
        finished = [g["id"] for g in games if g.get("gameState") in ("OFF", "FINAL")]
        for gid, box in nhl.iter_boxscores(finished, skip_errors=True):
            away, home = box.get("awayTeam", {}), box.get("homeTeam", {})
            print(f"  {gid}: {away.get('abbrev')} {away.get('score')} @ {home.get('abbrev')} {home.get('score')}")
        standings = nhl.get_standings(args.date)
        print(f"{len(standings)} teams in standings; leader: "
              + json.dumps(standings[0].get("teamName", {}).get("default") if standings else None))
