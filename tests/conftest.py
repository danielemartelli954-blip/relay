import pytest


@pytest.fixture(autouse=True)
def _own_relay_home(tmp_path_factory, monkeypatch):
    """`init` records the project as set up on this computer: tests must not write that into the real settings."""
    monkeypatch.setenv("RELAY_HOME", str(tmp_path_factory.mktemp("relay-home")))
    # the companion keeps permissions, audit log and learning memory in its own folder (APPDATA by default)
    monkeypatch.setenv("RELAY_COMPANION_HOME", str(tmp_path_factory.mktemp("companion-home")))
