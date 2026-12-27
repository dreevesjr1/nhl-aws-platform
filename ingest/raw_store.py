import json
from datetime import date

def season_for(game_id):
    season_first_half = int(str(game_id)[0:4])
    season_second_half = int(season_first_half) + 1
    season_second_half = str(season_second_half)
    season = str(season_first_half) + str(season_second_half)
    return season

def date_prefix(season, day):
    raise NotImplementedError

def boxscore_key(game_id, day):
    raise NotImplementedError

class RawStore:
    def __init__(self, s3, bucket):
        self._s3 = s3
        self.bucket = bucket

    def put_boxscore(self, game_id, day, box):
        raise NotImplementedError

    def existing_keys(self, prefix):
        raise NotImplementedError