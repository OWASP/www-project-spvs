"""Thin wrapper around the GitHub REST API used by the control checks.

Security notes:
- The token is held only in memory (in the `requests.Session`'s default
  headers) and is never logged or written to disk by this module.
- `requests` verifies TLS certificates by default and nothing here
  disables that (no `verify=False` anywhere) -- keep it that way.
- `api_base_url` is user-supplied (via `--api-base-url`, for GitHub
  Enterprise Server support) but this is a local CLI the user runs
  against a target *they* choose, not a service accepting input from
  anyone else -- so an arbitrary/attacker-controlled base URL isn't a
  realistic SSRF path here the way it would be in a server handling
  untrusted requests.
"""

from __future__ import annotations

import requests  # well-maintained GitHub API client -- see requirements.txt


class GitHubAPIError(Exception):
    """Raised for conditions a caller can't reasonably branch on, like rate limiting."""

    def __init__(self, status_code: int, message: str):
        super().__init__(f"GitHub API error {status_code}: {message}")
        self.status_code = status_code


class GitHubClient:
    """Authenticated session wrapper around the GitHub REST API.

    Every check function in `checks/` receives one of these; they call
    `.get()`/`.get_all_pages()` and branch on the returned status code
    themselves (see `get()`'s docstring for why).
    """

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
        """GET a paginated list endpoint, following `page` until exhausted.

        Uses GitHub's classic `page`/`per_page` pagination (not `Link`
        header following) since every endpoint the checks call supports it
        and it keeps this method simple. Stops as soon as a page comes back
        short of `per_page`, which is the standard "last page" signal.
        """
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
