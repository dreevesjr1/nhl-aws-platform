import argparse
import json
import logging
import os
from datetime import date, timedelta
import boto3

from nhl_client import NHLClient

log = logging.getLogger(__name__)
BUCKET = os.environ["NHL_BUCKET"]
REGULAR_SEASON = 2

def season_for(game_id):
    start = int(str(game_id)[:4])
    return f"{start}{start + 1}"

