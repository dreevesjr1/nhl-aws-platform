import types
from nhl_client import NHLClient
from tests.fake_server import FakeResponse, FakeSession

def test_boxscore_requets_correct_url():
    session = FakeSession([FakeResponse(200,{"id": 2026020400})])
    