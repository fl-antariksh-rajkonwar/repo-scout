"""Thin GitHub REST API client with disk caching and rate-limit handling.

Reads GITHUB_TOKEN from the environment (loaded from .env). Never logs or
prints the token.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

import config
from sanitize import sanitize

load_dotenv(config.BASE_DIR / ".env")


class GitHubClientError(RuntimeError):
    """Raised when a GitHub API request fails after retries."""


class GitHubClient:
    def __init__(self, cache_dir: Path | None = None) -> None:
        self.base_url = config.GITHUB_API_BASE.rstrip("/")
        self.cache_dir = cache_dir or config.GITHUB_CACHE_DIR
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()

        token = os.getenv("GITHUB_TOKEN", "").strip()
        self.has_token = bool(token)

        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": config.GITHUB_API_VERSION,
            "User-Agent": "repo-scout/0.1",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self.session.headers.update(headers)
        self._last_request_at = 0.0

    def _cache_path(self, url: str, params: dict[str, Any] | None, accept: str | None) -> Path:
        key_payload = json.dumps(
            {"url": url, "params": params or {}, "accept": accept or ""},
            sort_keys=True,
        )
        digest = hashlib.sha256(key_payload.encode("utf-8")).hexdigest()
        return self.cache_dir / f"{digest}.json"

    def _pace(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        wait = config.GITHUB_MIN_DELAY_SECONDS - elapsed
        if wait > 0:
            time.sleep(wait)

    def _sleep_for_rate_limit(self, response: requests.Response, attempt: int) -> bool:
        """Sleep until the limit resets. Return False if GitHub gave no reset time."""
        retry_after = response.headers.get("Retry-After")
        reset_ts = response.headers.get("X-RateLimit-Reset")
        remaining = response.headers.get("X-RateLimit-Remaining")
        reset_known = True
        if retry_after and retry_after.isdigit():
            wait_seconds = int(retry_after) + 1
        elif remaining == "0" and reset_ts and reset_ts.isdigit():
            wait_seconds = max(int(reset_ts) - int(time.time()) + 2, 1)
        else:
            reset_known = False
            wait_seconds = min(2 ** (attempt + 1), 60)

        print(f"  [github] Rate limited ({response.status_code}); waiting {wait_seconds}s before retry...")
        time.sleep(wait_seconds)
        return reset_known

    def get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
        *,
        accept: str | None = None,
        use_cache: bool = True,
        allow_statuses: tuple[int, ...] = (),
        raw_text: bool = False,
    ) -> dict[str, Any]:
        """Perform a cached GET request and return {status, data, headers_meta, cached}."""
        url = path if path.startswith("http") else f"{self.base_url}/{path.lstrip('/')}"
        cache_file = self._cache_path(url, params, accept)

        if use_cache and cache_file.exists():
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            cached["cached"] = True
            return cached

        req_headers = {"Accept": accept} if accept else None

        last_error: str | None = None
        attempt = 0
        while attempt < config.GITHUB_MAX_RETRIES:
            self._pace()
            try:
                response = self.session.get(
                    url,
                    params=params,
                    headers=req_headers,
                    timeout=config.GITHUB_REQUEST_TIMEOUT,
                )
                self._last_request_at = time.monotonic()
            except requests.RequestException as exc:
                last_error = str(exc)
                wait_seconds = min(2 ** (attempt + 1), 30)
                print(f"  [github] Network error on {path}: {exc}. Retrying in {wait_seconds}s...")
                time.sleep(wait_seconds)
                attempt += 1
                continue

            status = response.status_code

            if status == 202:
                wait_seconds = min(2 ** (attempt + 1), 20)
                print(f"  [github] 202 Accepted (still computing) for {path}; retrying in {wait_seconds}s...")
                time.sleep(wait_seconds)
                attempt += 1
                continue

            if status == 429 or (
                status == 403
                and (
                    response.headers.get("X-RateLimit-Remaining") == "0"
                    or "rate limit" in response.text.lower()
                )
            ):
                last_error = f"HTTP {status}: rate limit persisted after retries"
                # A wait with a known reset time does not use up a retry.
                if not self._sleep_for_rate_limit(response, attempt):
                    attempt += 1
                continue

            if status >= 500:
                last_error = f"HTTP {status}"
                wait_seconds = min(2 ** (attempt + 1), 30)
                print(f"  [github] Server error {status} on {path}; retrying in {wait_seconds}s...")
                time.sleep(wait_seconds)
                attempt += 1
                continue

            if status == 200 or status in allow_statuses:
                data: Any = response.text if raw_text else (
                    response.json() if response.content else None
                )
                payload = {
                    "status": status,
                    "data": sanitize(data),
                    "url": url,
                    "params": params or {},
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                    "rate_limit_remaining": response.headers.get("X-RateLimit-Remaining"),
                    "cached": False,
                }
                if use_cache:
                    cache_file.write_text(
                        json.dumps(payload, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
                return payload

            last_error = f"HTTP {status}: {response.text[:300]}"
            break

        raise GitHubClientError(f"GitHub GET failed for {path} ({params}): {last_error}")

    def search_repositories(
        self,
        query: str,
        *,
        per_page: int = 25,
        page: int = 1,
        sort: str = "stars",
        order: str = "desc",
    ) -> dict[str, Any]:
        return self.get(
            "/search/repositories",
            params={
                "q": query,
                "sort": sort,
                "order": order,
                "per_page": per_page,
                "page": page,
            },
        )

    def get_star_history(
        self,
        full_name: str,
        *,
        per_page: int = 30,
        page: int = 1,
    ) -> dict[str, Any]:
        """Fetch privacy-safe weekly star history buckets for a repo.

        Allows 403/404/410/422 so callers can cleanly fall back if unavailable.
        """
        return self.get(
            f"/repos/{full_name}/stargazers/history",
            params={"per_page": per_page, "page": page},
            allow_statuses=(403, 404, 410, 422),
        )
