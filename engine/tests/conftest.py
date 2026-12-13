"""Shared fixtures: in-memory engine instances wired to the bundled policy set."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from atr_engine.app import create_app
from atr_engine.config import DEFAULT_POLICY_FILE, Settings


def build_client(mode: str = "shadow") -> TestClient:
    settings = Settings(
        mode=mode,
        database_url="sqlite://",  # in-memory, isolated per app
        policy_file=DEFAULT_POLICY_FILE,
    )
    return TestClient(create_app(settings))


@pytest.fixture
def client():
    with build_client("shadow") as c:
        yield c


@pytest.fixture
def enforce_client():
    with build_client("enforce") as c:
        yield c


@pytest.fixture
def client_factory():
    made: list[TestClient] = []

    def _make(mode: str = "shadow") -> TestClient:
        c = build_client(mode)
        made.append(c)
        return c

    yield _make
    for c in made:
        c.close()
