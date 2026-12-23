"""Stage 2: Pure-code repository filtering (no AI, no extra API calls).

Reads data/raw_repos.json, applies deterministic drop rules, keeps at most
config.MAX_FILTERED_REPOS ranked by stars per day of age, and writes:
  - data/filtered_repos.json
  - data/dropped_log.json
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from typing import Any

import config

NON_CODE_LANGUAGES = {
    None,
    "",
    "Markdown",
    "Plain Text",
    "TeX",
    "JSON",
    "YAML",
    "TOML",
    "CSV",
    "Rich Text Format",
    "Roff",
    "MDX",
}

LIGHT_OR_DOC_LANGUAGES = {"Shell", "PowerShell", "HTML", "CSS"}

AWESOME_TOPICS = {"awesome", "awesome-list", "curated-list", "reading-list", "paper-list"}
TUTORIAL_TOPICS = {
    "tutorial",
    "tutorials",
    "course",
    "courses",
    "handbook",
    "textbook",
    "cookbook",
    "bootcamp",
    "cheatsheet",
    "roadmap",
    "learning",
    "education",
}

AWESOME_PATTERNS = [
    re.compile(r"\bawesome\b"),
    re.compile(r"\bcurated\s+(list|collection|map|library|index|resources?)\b"),
    re.compile(r"\breading\s+list\b"),
    re.compile(r"\bpaper\s+list\b"),
    re.compile(r"\bresearch\s+papers\b.*\bcollection\b"),
    re.compile(r"\bcollection\s+of\b.*\bresearch\s+papers\b"),
]

TUTORIAL_PATTERNS = [
    re.compile(r"\btutorials?\b"),
    re.compile(r"\bcourses?\b"),
    re.compile(r"\bbootcamp\b"),
    re.compile(r"\bhandbook\b"),
    re.compile(r"\btextbook\b"),
    re.compile(r"\bcookbook\b"),
    re.compile(r"\bfrom\s+scratch\b"),
    re.compile(r"\bstep[- ]by[- ]step\b"),
    re.compile(r"\b(field|practical|complete|beginner'?s?|engineering|study)\s+guide\b"),
    re.compile(r"\bportfolio\s+projects?\b"),
    re.compile(r"\bsyllabus\b"),
    re.compile(r"\bcheat\s*sheet\b"),
    re.compile(r"\broadmap\b"),
    re.compile(r"\bin-action\b"),
    re.compile(r"实战|教程|指南|入门|学习笔记"),
]

PROMPT_SKILL_COLLECTION_PATTERNS = [
    re.compile(
        r"\b(collection|library|pack|catalog|directory|set|bundle)\s+of\b"
        r".{0,40}\b(prompts?|skills?|rules|personas?|agents?\.md|cursorrules|workflows?)\b"
    ),
    re.compile(r"\b(curated|awesome)\b.{0,30}\b(prompts?|skills?|rules|agents?\.md)\b"),
    re.compile(r"\b(prompts?|skills?)\s+(collection|library|pack|templates?|catalog)\b"),
    re.compile(r"\bagent\s+skills\b.{0,40}\b(bestselling|books?|marketing|ux|business)\b"),
    re.compile(r"\bsystem\s+prompts?\b"),
]

SHELL_OR_HTML_NON_TOOL_PATTERNS = [
    re.compile(r"\bskills?\b"),
    re.compile(r"\bprompts?\b"),
    re.compile(r"\brules\b"),
    re.compile(r"\bagents?\.md\b"),
    re.compile(r"\bcursorrules\b"),
    re.compile(r"\bcomparison\s+of\b"),
    re.compile(r"\batlas\b"),
    re.compile(r"\bguide\b"),
]


def _parse_iso(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def _check_drop_reason(repo: dict[str, Any]) -> tuple[str | None, str | None]:
    """Return (reason_bucket, detail) if the repo should be dropped, else (None, None)."""
    full_name = (repo.get("full_name") or "").lower()
    name = (repo.get("name") or "").lower()
    description = (repo.get("description") or "").lower()
    topics = [str(t).lower() for t in (repo.get("topics") or [])]
    topics_set = set(topics)
    blob = " ".join([full_name, description, " ".join(topics)])
    language = repo.get("language")
    stars = int(repo.get("stargazers_count") or 0)
    size_kb = int(repo.get("size_kb") or 0)

    if repo.get("fork"):
        return "fork", "GitHub fork flag is true"

    if repo.get("archived") or repo.get("disabled"):
        flag = "archived" if repo.get("archived") else "disabled"
        return "archived", f"Repository is {flag}"

    for entry in config.EXCLUDE_REPOS:
        needle = entry.strip().lower()
        if needle and (needle in full_name or needle == name):
            return "excluded", f"Matched config.EXCLUDE_REPOS entry '{entry}'"

    if stars > config.MAX_STARS:
        return "too established", f"{stars} stars exceeds cap of {config.MAX_STARS}"

    if topics_set & AWESOME_TOPICS:
        matched = sorted(topics_set & AWESOME_TOPICS)[0]
        return "awesome list", f"Topic '{matched}'"
    for pattern in AWESOME_PATTERNS:
        m = pattern.search(blob)
        if m:
            return "awesome list", f"Matched pattern '{m.group(0)}'"

    if topics_set & TUTORIAL_TOPICS:
        matched = sorted(topics_set & TUTORIAL_TOPICS)[0]
        return "tutorial/course", f"Topic '{matched}'"
    for pattern in TUTORIAL_PATTERNS:
        m = pattern.search(blob)
        if m:
            return "tutorial/course", f"Matched pattern '{m.group(0)}'"

    if size_kb <= 5:
        return "no real code", f"Repository size is only {size_kb} KB"

    if language in NON_CODE_LANGUAGES:
        return "no real code", f"Primary language is {language or 'None'} (no code language detected)"

    for pattern in PROMPT_SKILL_COLLECTION_PATTERNS:
        m = pattern.search(blob)
        if m:
            return "no real code", f"Prompt/skill collection pattern '{m.group(0)}'"

    if language in LIGHT_OR_DOC_LANGUAGES:
        for pattern in SHELL_OR_HTML_NON_TOOL_PATTERNS:
            m = pattern.search(blob)
            if m:
                return (
                    "no real code",
                    f"Language '{language}' with non-program pattern '{m.group(0)}'",
                )

    return None, None


def run_stage2() -> dict[str, Any]:
    if not config.RAW_REPOS_PATH.exists():
        raise FileNotFoundError(f"Missing {config.RAW_REPOS_PATH}. Run stage1 first.")

    raw = json.loads(config.RAW_REPOS_PATH.read_text(encoding="utf-8"))
    repos: list[dict[str, Any]] = raw.get("repos") or []
    now = datetime.now(timezone.utc)

    passing: list[dict[str, Any]] = []
    dropped: list[dict[str, Any]] = []

    for repo in repos:
        created_dt = _parse_iso(repo.get("created_at"))
        if created_dt is not None:
            age_days = max((now - created_dt).total_seconds() / 86400.0, 1.0)
        else:
            age_days = None

        stars = int(repo.get("stargazers_count") or 0)
        stars_per_day = round(stars / age_days, 3) if age_days is not None else 0.0

        reason, detail = _check_drop_reason(repo)
        if reason is not None:
            dropped.append(
                {
                    "full_name": repo.get("full_name"),
                    "html_url": repo.get("html_url"),
                    "stargazers_count": stars,
                    "age_days": round(age_days, 1) if age_days is not None else None,
                    "stars_per_day": stars_per_day,
                    "language": repo.get("language"),
                    "reason": reason,
                    "detail": detail,
                }
            )
            continue

        enriched = dict(repo)
        enriched["age_days"] = round(age_days, 1) if age_days is not None else None
        enriched["stars_per_day"] = stars_per_day
        passing.append(enriched)

    passing.sort(
        key=lambda r: (r["stars_per_day"], r.get("stargazers_count", 0)),
        reverse=True,
    )

    kept = passing[: config.MAX_FILTERED_REPOS]
    cutoff_dropped = passing[config.MAX_FILTERED_REPOS :]
    for rank, repo in enumerate(cutoff_dropped, start=config.MAX_FILTERED_REPOS + 1):
        dropped.append(
            {
                "full_name": repo.get("full_name"),
                "html_url": repo.get("html_url"),
                "stargazers_count": repo.get("stargazers_count", 0),
                "age_days": repo.get("age_days"),
                "stars_per_day": repo.get("stars_per_day"),
                "language": repo.get("language"),
                "reason": "below cutoff",
                "detail": (
                    f"Ranked #{rank} by stars/day ({repo.get('stars_per_day')}); "
                    f"cutoff is top {config.MAX_FILTERED_REPOS}"
                ),
            }
        )

    reason_counts = dict(Counter(item["reason"] for item in dropped))

    filtered_output = {
        "generated_at": now.isoformat(),
        "input_count": len(repos),
        "passed_before_cutoff": len(passing),
        "kept_count": len(kept),
        "dropped_count": len(dropped),
        "max_stars": config.MAX_STARS,
        "max_filtered_repos": config.MAX_FILTERED_REPOS,
        "exclude_repos": config.EXCLUDE_REPOS,
        "dropped_by_reason": reason_counts,
        "repos": kept,
    }
    dropped_output = {
        "generated_at": now.isoformat(),
        "dropped_count": len(dropped),
        "dropped_by_reason": reason_counts,
        "dropped": dropped,
    }

    config.FILTERED_REPOS_PATH.write_text(
        json.dumps(filtered_output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    config.DROPPED_LOG_PATH.write_text(
        json.dumps(dropped_output, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(f"Stage 2 complete: {len(repos)} input -> {len(passing)} passed rules -> {len(kept)} kept, {len(dropped)} dropped.")
    print("Dropped by reason:")
    for reason, count in sorted(reason_counts.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  - {reason}: {count}")
    print(f"Saved {config.FILTERED_REPOS_PATH}")
    print(f"Saved {config.DROPPED_LOG_PATH}")

    return {"filtered": filtered_output, "dropped": dropped_output}


if __name__ == "__main__":
    run_stage2()
