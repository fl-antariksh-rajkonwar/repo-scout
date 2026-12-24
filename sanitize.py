"""Remove person fields and email addresses from GitHub response data."""

from __future__ import annotations

import base64
import re
from typing import Any

# Fields that describe a person. "author"/"committer" keep only their date.
PERSON_KEYS = {
    "actor",
    "archived_by",
    "assignee",
    "assignees",
    "author",
    "closed_by",
    "committer",
    "creator",
    "email",
    "merged_by",
    "owner",
    "requested_reviewers",
    "user",
    "verification",  # signed payload repeats names and emails
}
# Free text the tool never reads. Both keys hold strings in issues and commits.
DROP_TEXT_KEYS = {"body", "message"}
# Identity fields of a user object that appears directly, e.g. in /contributors.
USER_OBJECT_KEYS = {"login", "id", "node_id", "gravatar_id", "name", "url", "site_admin", "user_view_type"}

EMAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._+-])(?!git@)[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+"
    r"(?!(?:png|jpe?g|gif|svg|webp)\b)[A-Za-z]{2,}\b"
)
def _license_summary(value: dict[str, Any]) -> dict[str, Any]:
    """Keep a licence file's title and link. The text often names its author."""
    text = base64.b64decode(value["content"]).decode("utf-8", "replace")
    lines = (line.strip(" \t#*=") for line in text.splitlines())
    title = next((l for l in lines if l and not l.lower().startswith("copyright")), "")
    return {"title": sanitize(title[:120]), "html_url": value.get("html_url")}


def sanitize(value: Any) -> Any:
    if isinstance(value, str):
        return EMAIL_RE.sub("[email removed]", value)
    if isinstance(value, list):
        return [sanitize(item) for item in value]
    if not isinstance(value, dict):
        return value
    if "license" in value and "content" in value and "path" in value:
        return _license_summary(value)

    is_user = "login" in value or "email" in value
    cleaned: dict[str, Any] = {}
    for key, item in value.items():
        if is_user and (key in USER_OBJECT_KEYS or key.endswith("_url")):
            continue
        if key in ("author", "committer") and isinstance(item, dict) and "date" in item:
            cleaned[key] = {"date": item["date"]}
            continue
        if key in PERSON_KEYS:
            continue
        if key in DROP_TEXT_KEYS and (item is None or isinstance(item, str)):
            continue
        cleaned[key] = sanitize(item)
    return cleaned
