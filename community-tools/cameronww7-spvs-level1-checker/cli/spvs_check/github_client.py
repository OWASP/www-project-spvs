"""Thin wrapper around the GitHub REST API used by the control checks."""

from __future__ import annotations

import requests


class GitHubAPIError(Exception):
    def __init__(self, status_code: int, message: str):
        super().__init__(f"GitHub API error {status_code}: {message}")
        self.status_code = status_code


class GitHubClient:
    def __init__(self, token: str, api_base_url: str = "https://api.github.com"):
        self.api_base_url = api_base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
        )

    def get(self, path: str, params: dict | None = None) -> tuple[int, dict | list | None]:
        """GET a path, returning (status_code, json_body_or_None).

        Callers are expected to branch on status_code themselves (e.g. 404
        means "feature disabled" for several security-settings endpoints,
        not a hard error), so this does not raise on non-2xx by default.
        """
        resp = self.session.get(f"{self.api_base_url}{path}", params=params)
        if resp.status_code == 403 and "rate limit" in resp.text.lower():
            raise GitHubAPIError(403, "rate limited by GitHub API")
        try:
            body = resp.json() if resp.content else None
        except ValueError:
            body = None
        return resp.status_code, body

    def get_all_pages(self, path: str, params: dict | None = None) -> list:
        """GET a paginated list endpoint, following `page` until exhausted."""
        results: list = []
        page = 1
        params = dict(params or {})
        while True:
            params["per_page"] = 100
            params["page"] = page
            status, body = self.get(path, params=params)
            if status != 200 or not body:
                break
            results.extend(body)
            if len(body) < 100:
                break
            page += 1
        return results
