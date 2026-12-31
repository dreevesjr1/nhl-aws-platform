import json
from datetime import date


def season_for(game_id):
    game_id = str(game_id)
    if len(game_id) != 10 or not game_id.isdigit():
        raise ValueError(f"Not an NHL game ID:{game_id!r}")

    season_first_half = int(game_id[0:4])
    season_second_half = int(season_first_half) + 1
    season = str(season_first_half) + str(season_second_half)
    return season


def date_prefix(season, day):
    return f"raw/boxscore/season={season}/date={day}/"


def boxscore_key(game_id, day):
    return f"{date_prefix(season_for(game_id), day)}game_{game_id}.json"


class RawStore:
    def __init__(self, s3, bucket):
        self._s3 = s3
        self.bucket = bucket

    def put_boxscore(self, game_id, day, box):
        raise NotImplementedError

    def existing_keys(self, prefix):
        raise NotImplementedError
