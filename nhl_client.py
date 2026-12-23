import requests
from datetime import date

BASE_URL = "https://api-web.nhle.com/v1"

class NHLClient:
    def __init__(self, base_url=BASE_URL, timeout=15.0, session=None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = session or requests.Session()

    def _get(self, path):
        url = f"{self.base_url}{path}"
        resp = self._session.get(url, timeout=self.timeout)
        return resp.json()

    def get_schedule(self, day):
        day_str = _date_str(day)
        data = self._get(f"/schedule/{day_str}")
        for entry in data.get("gameWeek", []):
            if entry.get("date") == day_str:
                return entry.get("games", [])
        return []

    def get_boxscore(self, game_id):
        return self._get(f"/gamecenter/{game_id}/boxscore")

    def iter_boxscores(self, game_ids):
        for game_id in game_ids:
            print(f"fetching {game_id}")
            box = self.get_boxscore(game_id)
            yield game_id, box

    def get_boxscores(self, game_ids):
        return dict(self.iter_boxscores(game_ids))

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