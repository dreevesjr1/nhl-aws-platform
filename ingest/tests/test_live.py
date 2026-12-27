import os
import pytest
from nhl_client import NHLClient

live = pytest.mark.skipif(os.getenv("NHL_LIVE") != "1",
                          reason="live API test; set NHL_LIVE=1")

@live
def test_live_standings_have_32_teams():
    data = NHLClient()._get("/standings/now")
    assert "standings" in data
    assert len(data["standings"]) == 32