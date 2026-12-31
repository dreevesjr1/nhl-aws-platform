from datetime import date

import pytest

from raw_store import season_for, boxscore_key, date_prefix

def test_season_comes_from_the_game_id():
    assert season_for(2025020001) == "20252026"

def test_season_accepts_a_string_game_id():
    assert season_for("2024030111") == "20242025"

def test_bad_game_id_is_rejected():
    with pytest.raises(ValueError):
        season_for(12345)

#     start here, three tests pass

def test_boxscore_key_layout():
    key = boxscore_key(2025020001, "2025-10-07")

    assert key == "raw/boxscore/season=20252026/date=2025-10-07/game_2025020001.json"

def test_boxscore_key_accepts_a_date_object():
    key = boxscore_key("20252026", date(2025, 10, 7))

    assert key == "raw/boxscore/season=20252026/date=2025-10-07/game_2025020001.json"

def test_date_prefix_is_the_folder_of_the_key():
    prefix = date_prefix("20252026", date(2025, 10, 7))

    assert prefix == "raw/boxscore/season=20252026/date=2025-10-07/"
    assert boxscore_key(2025020001, "2025-10-07").startswith(prefix)