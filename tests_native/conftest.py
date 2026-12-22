"""Test isolation."""

import pytest


@pytest.fixture(autouse=True)
def isolated_home(monkeypatch, tmp_path_factory):
    # Why: default features provision ~/.librus-mcp; never the developer's real state.
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
