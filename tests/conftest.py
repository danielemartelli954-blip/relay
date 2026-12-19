import pytest


@pytest.fixture(autouse=True)
def _own_relay_home(tmp_path_factory, monkeypatch):
    """`init` records the project as set up on this computer: tests must not write that into the real settings."""
    monkeypatch.setenv("RELAY_HOME", str(tmp_path_factory.mktemp("relay-home")))
