"""Re-rank saved Stage 3 results with chosen score weights."""

from __future__ import annotations

from typing import Any

import config


def rank(repos: list[dict[str, Any]], weights: dict[str, float]) -> list[dict[str, Any]]:
    """Return copies of repos with new score and rank, best first.

    Weights are divided by their total, so scores stay between 0 and 1. With
    config.SCORE_WEIGHTS this reproduces the saved Stage 3 ranking.
    """
    total = round(sum(weights.values()), 6)
    if total <= 0:
        return [dict(repo) for repo in repos]
    ranked = [
        {
            **repo,
            "score": round(sum(repo["scaled_inputs"][k] * w for k, w in weights.items()) / total, 4),
        }
        for repo in repos
    ]
    ranked.sort(key=lambda r: (r["score"], r.get("stars_30d") or 0), reverse=True)
    for position, repo in enumerate(ranked, start=1):
        repo["rank"] = position
    return ranked


if __name__ == "__main__":
    import json

    saved = json.loads(config.SCORED_REPOS_PATH.read_text(encoding="utf-8"))["repos"]
    again = rank(saved, config.SCORE_WEIGHTS)
    same = [(r["full_name"], r["rank"], r["score"]) for r in saved] == [
        (r["full_name"], r["rank"], r["score"]) for r in again
    ]
    print(f"Default weights reproduce the saved ranking of {len(saved)} repositories: {same}")
    raise SystemExit(0 if same else 1)
