import logging
from datetime import date, timedelta

from raw_store import boxscore_key, date_prefix, season_for

log = logging.getLogger(__name__)

def daterange(start, end):
    raise NotImplementedError

def backfill(nhl, store, start, end):
    raise NotImplementedError
