"""Thin wrapper around the GitHub REST API used by the control checks.

Security notes:
- The token is held only in memory (in the `requests.Session`'s default
  headers) and is never logged or written to disk by this module.
- `requests` verifies TLS certificates by default and nothing here
  disables that (no `verify=False` anywhere) -- keep it that way.
- Every request sets an explicit timeout. Without one, `requests` waits
  forever, which in CI means a hung connection silently burns the job's
  entire time budget instead of failing. See `DEFAULT_TIMEOUT`.
- `api_base_url` is user-supplied (via `--api-base-url`, for GitHub
  Enterprise Server support) but this is a local CLI the user runs
  against a target *they* choose, not a service accepting input from
  anyone else -- so an arbitrary/attacker-controlled base URL isn't a
  realistic SSRF path here the way it would be in a server handling
  untrusted requests.
"""

from __future__ import annotations

import requests  # well-maintained GitHub API client -- see requirements.txt

from spvs_check import __version__

# (connect, read) seconds. Generous enough for a slow GHES instance,
# bounded enough that a black-holed connection fails rather than hangs.
DEFAULT_TIMEOUT = (10, 30)

# Upper bound on pages followed by get_all_pages(). At 100 items per page
# this is 5,000 records, far past any realistic collaborator/secret list.
# The cap exists so a misbehaving endpoint that always returns a full page
# cannot spin forever against the caller's rate limit.
MAX_PAGES = 50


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

    def __init__(
        self,
        token: str,
        api_base_url: str = "https://api.github.com",
        timeout: tuple[float, float] | float = DEFAULT_TIMEOUT,
    ):
        self.api_base_url = api_base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                # GitHub asks every client to identify itself and may reject
                # requests that don't.
                "User-Agent": f"spvs-cli-level1-checker/{__version__}",
            }
        )

    def get(self, path: str, params: dict | None = None) -> tuple[int, dict | list | None]:
        """GET a path, returning (status_code, json_body_or_None).

        Callers are expected to branch on status_code themselves (e.g. 404
        means "feature disabled" for several security-settings endpoints,
        not a hard error), so this does not raise on non-2xx by default.

        Raises:
            GitHubAPIError: if the request was rate limited. This is raised
                rather than returned because no check can do anything
                useful with it, and continuing would spend the remaining
                checks re-hitting the same wall one request at a time.
        """
        resp = self.session.get(f"{self.api_base_url}{path}", params=params, timeout=self.timeout)

        # Primary rate limiting is a 403/429 with the remaining counter at
        # zero; secondary ("abuse") limiting is a 403 whose body explains
        # itself but whose counter may be non-zero. Catch both.
        if resp.status_code in (403, 429):
            if resp.headers.get("x-ratelimit-remaining") == "0":
                reset = resp.headers.get("x-ratelimit-reset", "unknown")
                raise GitHubAPIError(resp.status_code, f"rate limit exhausted (resets at epoch {reset})")
            if "rate limit" in resp.text.lower() or "secondary" in resp.text.lower():
                raise GitHubAPIError(resp.status_code, "rate limited by GitHub API")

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
        short of `per_page`, which is the standard "last page" signal, or
        at `MAX_PAGES` as a backstop.
        """
        results: list = []
        base_params = dict(params or {})
        for page in range(1, MAX_PAGES + 1):
            # A fresh dict per page: handing the same mutable dict to every
            # request means anything that holds onto it sees only the last
            # page's values.
            status, body = self.get(path, params={**base_params, "per_page": 100, "page": page})
            if status != 200 or not body:
                break
            results.extend(body)
            if len(body) < 100:
                break
        return results
