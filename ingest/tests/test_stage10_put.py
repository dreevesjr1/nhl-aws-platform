import json

from raw_store import RawStore
from fakes import FakeS3

def make_store():
    s3 = FakeS3()
    return RawStore(s3, bucket="nhl-test"), s3

def test_put_writes_to_the_right_bucket_and_key():
    store, s3 = make_store()

    store.put_boxscore(2025020001, "2025-10-07", {"id": 2025020001})

    assert s3.put_calls[0]["Bucket"] == "nhl-test"
    assert s3.put_calls[0]["Key"] == "raw/boxscore/season=20252026/date=2025-10-07/game_2025020001.json"

def test_put_returns_the_key():
    store, s3 = make_store()

    key = store.put_boxscore(2025020001, "2025-10-07", {})

    assert key == "raw/boxscore/season=20252026/date=2025-10-07/game_2025020001.json"

def test_put_body_is_the_json_bytes():
    store, s3 = make_store()

    key = store.put_boxscore(2025020001, "2025-10-07", {"homeTeam": {"abbrev": "TOR"}})

    body = s3.objects[("nhl-test", key)]
    assert isinstance(body, bytes)
    assert json.loads(body) == {"homeTeam": {"abbrev": "TOR"}}

def test_put_sets_json_content_type():
    store, s3 = make_store()

    store.put_boxscore(2025020001, "2025-10-07", {})

    assert s3.put_calls[0]["ContentType"] == "application/json"

def test_same_game_twice_is_still_one_object():
    store, s3 = make_store()

    store.put_boxscore(2025020001, "2025-10-07", {"v": 1})
    store.put_boxscore(2025020001, "2025-10-07", {"v": 2})

    assert len(s3.objects) == 1