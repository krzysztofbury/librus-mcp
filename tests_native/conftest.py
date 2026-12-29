"""Test isolation and the limits that catch a hang."""

import pytest

from tests_native.deadlines import HANG_SECONDS, TEST_TIMEOUT_SECONDS


def pytest_itemcollected(item):
    item.add_marker(pytest.mark.timeout(TEST_TIMEOUT_SECONDS))


@pytest.fixture(autouse=True)
def isolated_home(monkeypatch, tmp_path_factory):
    # Why: default features provision ~/.librus-mcp; never the developer's real state.
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))


@pytest.fixture(autouse=True)
def discover_waits_for_a_slow_start(monkeypatch):
    # Why: the SDK gives discover 10 s, and over stdio that includes starting the server.
    monkeypatch.setattr("mcp.client.session.DISCOVER_TIMEOUT_SECONDS", HANG_SECONDS)
