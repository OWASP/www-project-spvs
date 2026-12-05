"""Shared test fixtures: a FakeClient so checks never hit the live GitHub API."""

from __future__ import annotations

import pytest


class FakeClient:
    """Stand-in for GitHubClient. Responses are keyed by exact path string."""

    def __init__(self, responses: dict[str, tuple[int, object]], pages: dict[str, list] | None = None):
        self.responses = responses
        self.pages = pages or {}

    def get(self, path: str, params: dict | None = None):
        if path not in self.responses:
            raise AssertionError(f"FakeClient has no canned response for path={path!r}")
        return self.responses[path]

    def get_all_pages(self, path: str, params: dict | None = None) -> list:
        return self.pages.get(path, [])


@pytest.fixture
def fake_client_factory():
    def _make(responses: dict | None = None, pages: dict | None = None) -> FakeClient:
        return FakeClient(responses or {}, pages or {})

    return _make
