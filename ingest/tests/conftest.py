import time
import pytest

@pytest.fixture(autouse=True)
def no_real_sleep(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda seconds: None)

def do_nothing(seconds):
    return None