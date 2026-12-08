"""Shared test fixtures: a FakeClient so checks never hit the live GitHub API."""

from __future__ import annotations

import pytest


class FakeClient:
    """Stand-in for GitHubClient. Responses are keyed by exact path string.

    Records the params each path was called with, so a test can assert that
    a check sent the query parameters it is supposed to (`per_page=1` on
    code-scanning analyses, `path=` on commits). Previously params were
    accepted and discarded, which meant no test could catch a check quietly
    asking the API the wrong question.
    """

    def __init__(self, responses: dict[str, tuple[int, object]], pages: dict[str, list] | None = None):
        self.responses = responses
        self.pages = pages or {}
        self.calls: list[tuple[str, dict | None]] = []

    def get(self, path: str, params: dict | None = None):
        self.calls.append((path, params))
        if path not in self.responses:
            raise AssertionError(f"FakeClient has no canned response for path={path!r}")
        return self.responses[path]

    def get_all_pages(self, path: str, params: dict | None = None) -> list:
        self.calls.append((path, params))
        return self.pages.get(path, [])

    def params_for(self, path: str) -> dict | None:
        """The params passed on the first call to `path`, for assertions."""
        for called_path, params in self.calls:
            if called_path == path:
                return params
        raise AssertionError(f"{path!r} was never requested; called: {[c[0] for c in self.calls]}")


@pytest.fixture
def fake_client_factory():
    def _make(responses: dict | None = None, pages: dict | None = None) -> FakeClient:
        return FakeClient(responses or {}, pages or {})

    return _make
