"""Stage 1: Search GitHub for recent AI agent tooling repositories.

Saves deduplicated project-level metadata (no user names, emails, avatars,
or personal profiles) to data/raw_repos.json and tests the privacy-safe
/repos/{owner}/{repo}/stargazers/history endpoint on sample repos.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from typing import Any

import config
from github_client import GitHubClient, GitHubClientError
from run_state import get_run_time


def _strip_repo(item: dict[str, Any], category: str, query: str) -> dict[str, Any]:
    """Keep only project-level fields; drop owner profile details."""
    license_info = item.get("license")
    license_spdx = None
    if isinstance(license_info, dict):
        license_spdx = license_info.get("spdx_id") or license_info.get("name")

    return {
        "id": item.get("id"),
        "full_name": item.get("full_name"),
        "name": item.get("name"),
        "html_url": item.get("html_url"),
        "homepage": item.get("homepage") or None,
        "description": item.get("description") or "",
        "language": item.get("language") or None,
        "topics": item.get("topics") or [],
        "stargazers_count": item.get("stargazers_count", 0),
        "forks_count": item.get("forks_count", 0),
        "open_issues_count": item.get("open_issues_count", 0),
        "size_kb": item.get("size", 0),
        "fork": bool(item.get("fork", False)),
        "archived": bool(item.get("archived", False)),
        "disabled": bool(item.get("disabled", False)),
        "default_branch": item.get("default_branch") or "main",
        "license": license_spdx,
        "created_at": item.get("created_at"),
        "updated_at": item.get("updated_at"),
        "pushed_at": item.get("pushed_at"),
        "matched_categories": [category],
        "matched_queries": [query],
    }


def _test_star_history(client: GitHubClient, repos: list[dict[str, Any]], sample_size: int = 2) -> dict[str, Any]:
    """Test GET /repos/{owner}/{repo}/stargazers/history on a small sample."""
    # Pick repos with at least some stars so the response is informative.
    candidates = [r for r in repos if r.get("stargazers_count", 0) >= 20]
    if len(candidates) < sample_size:
        candidates = sorted(repos, key=lambda r: r.get("stargazers_count", 0), reverse=True)

    results: list[dict[str, Any]] = []
    for repo in candidates[:sample_size]:
        full_name = repo["full_name"]
        try:
            resp = client.get_star_history(full_name, per_page=10, page=1)
            data = resp.get("data")
            weeks_returned = len(data) if isinstance(data, list) else 0
            last_4_weeks_sum = None
            if isinstance(data, list) and data:
                last_4_weeks_sum = sum(
                    w.get("total", 0) for w in data[:4] if isinstance(w, dict)
                )
            results.append(
                {
                    "full_name": full_name,
                    "total_stars": repo.get("stargazers_count", 0),
                    "http_status": resp["status"],
                    "cached": resp["cached"],
                    "weeks_returned": weeks_returned,
                    "sum_first_4_weeks": last_4_weeks_sum,
                    "sample_buckets": data[:3] if isinstance(data, list) else data,
                    "error": None,
                }
            )
        except GitHubClientError as exc:
            results.append(
                {
                    "full_name": full_name,
                    "total_stars": repo.get("stargazers_count", 0),
                    "http_status": None,
                    "cached": False,
                    "weeks_returned": 0,
                    "sum_first_4_weeks": None,
                    "sample_buckets": None,
                    "error": str(exc),
                }
            )

    return {
        "endpoint": "/repos/{owner}/{repo}/stargazers/history",
        "api_version": config.GITHUB_API_VERSION,
        "tested_at": datetime.now(timezone.utc).isoformat(),
        "results": results,
    }


def run_stage1() -> dict[str, Any]:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    client = GitHubClient()

    if not client.has_token:
        print("WARNING: GITHUB_TOKEN is not set in .env. Running unauthenticated (10 search req/min, 60 core req/hr).")

    run_time = get_run_time()
    today = run_time.date()
    created_after = (today - timedelta(days=config.CREATED_WITHIN_DAYS)).isoformat()
    pushed_after = (today - timedelta(days=config.PUSHED_WITHIN_DAYS)).isoformat()
    common_filter = (
        f"created:>={created_after} pushed:>={pushed_after} "
        f"stars:{config.SEARCH_STAR_RANGE}"
    )

    print(f"Stage 1: Searching repos with {common_filter} (limit {config.PER_CATEGORY_LIMIT}/category)")

    by_full_name: dict[str, dict[str, Any]] = {}
    category_counts: dict[str, int] = {cat: 0 for cat in config.SEARCH_QUERIES}
    query_stats: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    for category, queries in config.SEARCH_QUERIES.items():
        for base_query in queries:
            if category_counts[category] >= config.PER_CATEGORY_LIMIT:
                break

            full_query = f"{base_query} {common_filter}"
            print(f"  [{category}] {base_query}")
            try:
                resp = client.search_repositories(
                    full_query,
                    per_page=config.SEARCH_PER_QUERY,
                    page=1,
                    sort="stars",
                    order="desc",
                )
            except GitHubClientError as exc:
                failures.append({"category": category, "query": full_query, "error": str(exc)})
                print(f"    FAILED: {exc}")
                continue

            data = resp.get("data") or {}
            items = data.get("items") or []
            total_count = data.get("total_count", 0)
            added_here = 0

            for item in items:
                full_name = item.get("full_name")
                if not full_name:
                    continue
                if full_name in by_full_name:
                    existing = by_full_name[full_name]
                    if category not in existing["matched_categories"]:
                        existing["matched_categories"].append(category)
                    if base_query not in existing["matched_queries"]:
                        existing["matched_queries"].append(base_query)
                    continue
                if category_counts[category] >= config.PER_CATEGORY_LIMIT:
                    continue
                by_full_name[full_name] = _strip_repo(item, category, base_query)
                category_counts[category] += 1
                added_here += 1

            query_stats.append(
                {
                    "category": category,
                    "query": base_query,
                    "github_total_count": total_count,
                    "fetched": len(items),
                    "new_unique_added": added_here,
                    "cached": resp["cached"],
                }
            )
            print(
                f"    total_count={total_count}, fetched={len(items)}, "
                f"new_unique={added_here}, cat_total={category_counts[category]}/{config.PER_CATEGORY_LIMIT}, "
                f"cached={resp['cached']}"
            )

    repos = sorted(
        by_full_name.values(),
        key=lambda r: r.get("stargazers_count", 0),
        reverse=True,
    )

    star_history_test = _test_star_history(client, repos, sample_size=2)

    output = {
        "generated_at": run_time.isoformat(),
        "date_window": {
            "created_after": created_after,
            "pushed_after": pushed_after,
            "star_range": config.SEARCH_STAR_RANGE,
            "per_category_limit": config.PER_CATEGORY_LIMIT,
        },
        "authenticated": client.has_token,
        "unique_repo_count": len(repos),
        "primary_category_counts": category_counts,
        "query_stats": query_stats,
        "failures": failures,
        "repos": repos,
    }

    config.RAW_REPOS_PATH.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    config.STAR_HISTORY_TEST_PATH.write_text(
        json.dumps(star_history_test, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"\nSaved {len(repos)} unique repos to {config.RAW_REPOS_PATH}")
    print(f"Saved star history test to {config.STAR_HISTORY_TEST_PATH}")
    if failures:
        print(f"Query failures: {len(failures)}")

    return {"output": output, "star_history_test": star_history_test}


if __name__ == "__main__":
    run_stage1()
