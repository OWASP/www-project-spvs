"""Tests for the HTTP layer in github_client.py.

Previously untested, despite carrying behavior several checks depend on:
the empty-body 204 path (V3.7.4 reads enabled/disabled purely from the
status code), pagination termination, and the rate-limit raise.

These drive a stubbed session rather than the network, so nothing here
touches the live GitHub API.
"""

from __future__ import annotations

import pytest

from spvs_check.github_client import DEFAULT_TIMEOUT, MAX_PAGES, GitHubAPIError, GitHubClient


class FakeResponse:
    def __init__(self, status_code=200, json_body=None, text="", headers=None, content=b"x"):
        self.status_code = status_code
        self._json_body = json_body
        self.text = text
        self.headers = headers or {}
        self.content = content if json_body is None else b"{}"

    def json(self):
        if self._json_body is None:
            raise ValueError("no json")
        return self._json_body


class FakeSession:
    """Returns queued responses in order and records every call."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.headers = {}

    def get(self, url, params=None, timeout=None):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        return self.responses.pop(0) if self.responses else FakeResponse(404, content=b"")


def _client(responses):
    client = GitHubClient("fake-token")
    client.session = FakeSession(responses)
    return client


# ---------- request construction ----------


def test_every_request_sets_a_timeout():
    """Without a timeout, requests waits forever and a hung connection stalls CI."""
    client = _client([FakeResponse(200, {"ok": True})])
    client.get("/repos/a/b")
    assert client.session.calls[0]["timeout"] == DEFAULT_TIMEOUT


def test_timeout_is_configurable():
    client = GitHubClient("t", timeout=5.0)
    client.session = FakeSession([FakeResponse(200, {"ok": True})])
    client.get("/repos/a/b")
    assert client.session.calls[0]["timeout"] == 5.0


def test_auth_and_user_agent_headers_are_set():
    client = GitHubClient("secret-token")
    assert client.session.headers["Authorization"] == "Bearer secret-token"
    assert client.session.headers["User-Agent"].startswith("spvs-cli-level1-checker/")


def test_base_url_trailing_slash_is_normalized():
    client = GitHubClient("t", api_base_url="https://ghe.example.com/api/v3/")
    client.session = FakeSession([FakeResponse(200, {})])
    client.get("/repos/a/b")
    assert client.session.calls[0]["url"] == "https://ghe.example.com/api/v3/repos/a/b"


# ---------- status/body handling ----------


def test_204_with_no_body_returns_none_not_an_error():
    """V3.7.4 reads enabled/disabled from 204-vs-404 alone; there is no JSON either way."""
    client = _client([FakeResponse(204, content=b"")])
    status, body = client.get("/repos/a/b/vulnerability-alerts")
    assert (status, body) == (204, None)


def test_non_json_body_degrades_to_none_rather_than_raising():
    client = _client([FakeResponse(200, json_body=None, content=b"<html>")])
    status, body = client.get("/repos/a/b")
    assert (status, body) == (200, None)


def test_404_is_returned_not_raised():
    """Callers branch on status themselves -- 404 means 'disabled' for several endpoints."""
    client = _client([FakeResponse(404, {"message": "Not Found"})])
    status, _ = client.get("/repos/a/b/branches/main/protection")
    assert status == 404


# ---------- rate limiting ----------


def test_exhausted_rate_limit_raises():
    client = _client([FakeResponse(403, headers={"x-ratelimit-remaining": "0", "x-ratelimit-reset": "123"})])
    with pytest.raises(GitHubAPIError) as exc:
        client.get("/repos/a/b")
    assert exc.value.status_code == 403


def test_secondary_rate_limit_raises():
    client = _client([FakeResponse(429, text="You have exceeded a secondary rate limit")])
    with pytest.raises(GitHubAPIError):
        client.get("/repos/a/b")


def test_plain_403_permission_denied_does_not_raise():
    """A scope problem must stay a `skipped` result, not become a rate-limit error."""
    client = _client([FakeResponse(403, {"message": "Must have admin rights"},
                                   headers={"x-ratelimit-remaining": "4999"})])
    status, _ = client.get("/repos/a/b/tags/protection")
    assert status == 403


# ---------- pagination ----------


def test_pagination_stops_on_a_short_page():
    client = _client([
        FakeResponse(200, [{"i": n} for n in range(100)]),
        FakeResponse(200, [{"i": 100}]),
    ])
    assert len(client.get_all_pages("/repos/a/b/collaborators")) == 101
    assert len(client.session.calls) == 2


def test_pagination_stops_on_an_empty_page():
    client = _client([FakeResponse(200, [{"i": 1}] * 100), FakeResponse(200, [])])
    assert len(client.get_all_pages("/x")) == 100


def test_pagination_is_capped_so_a_full_page_loop_cannot_spin_forever():
    client = _client([FakeResponse(200, [{"i": 1}] * 100) for _ in range(MAX_PAGES + 10)])
    client.get_all_pages("/x")
    assert len(client.session.calls) == MAX_PAGES


def test_pagination_requests_increment_the_page_param():
    client = _client([FakeResponse(200, [{"i": 1}] * 100), FakeResponse(200, [])])
    client.get_all_pages("/x")
    assert [call["params"]["page"] for call in client.session.calls] == [1, 2]
    assert client.session.calls[0]["params"]["per_page"] == 100
