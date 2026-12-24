"""Lookups available to Stage 4. Each returns {source_url, text, links}.

Fetched text is untrusted. Emails and @handles are removed, pages about people
are not opened, and no GitHub token is sent to outside sites.
"""

from __future__ import annotations

import html
import ipaddress
import re
import socket
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any
from urllib.parse import quote_plus, urldefrag, urljoin, urlparse

import requests

import config
from github_client import GitHubClient, GitHubClientError
from sanitize import sanitize

HANDLE_RE = re.compile(r"(?<![\w/`.])@[A-Za-z0-9][A-Za-z0-9-]*(?![\w/.-])")
URL_RE = re.compile(r"https?://[^\s\"'<>()\[\]`]+")
HTML_TAG_RE = re.compile(
    r"</?(?:a|b|br|center|code|details|div|em|h[1-6]|hr|i|img|kbd|li|ol|p|picture|pre|source|"
    r"span|strong|sub|summary|sup|table|tbody|td|th|thead|tr|ul|video)\b[^>]*>",
    re.IGNORECASE,
)
# Profile and people pages, and GitHub (reached through the API lookups instead).
BLOCKED_HOSTS = ("github.com", "linkedin.com", "twitter.com", "x.com", "facebook.com", "instagram.com")
BLOCKED_SEGMENTS = {"team", "people", "contributors", "author", "authors"}
PRICING_RE = re.compile(r"pric|/plans|billing", re.IGNORECASE)


def clean_text(text: str) -> str:
    return HANDLE_RE.sub("[handle removed]", sanitize(text or ""))


def strip_markup(text: str) -> str:
    """Drop badges, images, HTML tags and link targets so the text limit holds prose."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\[\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"^\s*\[[^\]]+\]:\s*\S+.*$", "", text, flags=re.MULTILINE)
    text = HTML_TAG_RE.sub("", text)
    text = html.unescape(text).replace("\xa0", " ")
    return re.sub(r"\n\s*\n+", "\n\n", re.sub(r"[ \t]{2,}", " ", text)).strip()


def can_open(url: str) -> bool:
    parts = urlparse(url)
    host = (parts.hostname or "").lower()
    if parts.scheme not in ("http", "https") or not host or parts.username:
        return False
    if any(host == blocked or host.endswith("." + blocked) for blocked in BLOCKED_HOSTS):
        return False
    # Y Combinator company pages are mostly founder profiles.
    if host.endswith("ycombinator.com") and parts.path.startswith("/companies"):
        return False
    if re.search(r"\.(png|jpe?g|gif|svg|webp|zip|gz|pdf|mp4)$", parts.path, re.IGNORECASE):
        return False
    return not BLOCKED_SEGMENTS.intersection(parts.path.lower().split("/"))


def _is_public_host(host: str) -> bool:
    try:
        addresses = socket.getaddrinfo(host, None)
    except OSError:
        return False
    return all(ipaddress.ip_address(item[4][0]).is_global for item in addresses)


class _PageText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.text: list[str] = []
        self.links: list[str] = []
        self._hidden = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style", "noscript", "svg"):
            self._hidden += 1
        href = dict(attrs).get("href")
        if tag == "a" and href:
            self.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style", "noscript", "svg") and self._hidden:
            self._hidden -= 1

    def handle_data(self, data: str) -> None:
        if not self._hidden and data.strip():
            self.text.append(data.strip())


def pick_links(urls: list[str]) -> list[str]:
    """Openable links, pricing pages first so the length limit does not cut them."""
    unique = dict.fromkeys(urldefrag(u.rstrip(".,:;"))[0] for u in urls)
    ordered = sorted((u for u in unique if can_open(u)), key=lambda u: not PRICING_RE.search(u))
    return ordered[: config.RESEARCH_MAX_LINKS]


def _result(source_url: str, text: str = "", links: list[str] | None = None) -> dict[str, Any]:
    return {
        "source_url": source_url,
        "text": clean_text(text)[: config.RESEARCH_TEXT_MAX_CHARS],
        "links": pick_links(links or []),
    }


def open_page(url: str) -> dict[str, Any]:
    current = url
    try:
        for _ in range(4):
            if not can_open(current) or not _is_public_host(urlparse(current).hostname):
                return _result(current, "Page not opened: address is blocked.")
            response = requests.get(
                current,
                headers={"User-Agent": "repo-scout/0.1"},
                timeout=config.GITHUB_REQUEST_TIMEOUT,
                allow_redirects=False,
                stream=True,
            )
            if response.is_redirect:
                current = urljoin(current, response.headers["Location"])
                continue
            kind = response.headers.get("Content-Type", "")
            if response.status_code != 200 or not kind.startswith("text/"):
                return _result(current, f"Page unavailable (HTTP {response.status_code}, {kind}).")
            body = next(response.iter_content(600_000), b"").decode(response.encoding or "utf-8", "replace")
            if "html" not in kind:
                return _result(current, body, URL_RE.findall(body))
            page = _PageText()
            page.feed(body)
            return _result(current, "\n".join(page.text), [urljoin(current, href) for href in page.links])
    except (requests.RequestException, ValueError) as exc:
        return _result(current, f"Page unavailable ({type(exc).__name__}).")
    return _result(current, "Page unavailable (too many redirects).")


def readme(client: GitHubClient, full_name: str) -> dict[str, Any]:
    source = f"https://github.com/{full_name}#readme"
    response = client.get(
        f"/repos/{full_name}/readme",
        accept="application/vnd.github.raw+json",
        allow_statuses=(403, 404),
        raw_text=True,
    )
    if response["status"] != 200:
        return _result(source, "No README found.")
    text = response["data"]
    return _result(source, strip_markup(text), URL_RE.findall(text))


def releases(client: GitHubClient, full_name: str) -> dict[str, Any]:
    source = f"https://github.com/{full_name}/releases"
    response = client.get(
        f"/repos/{full_name}/releases", params={"per_page": 30}, allow_statuses=(403, 404)
    )
    items = response["data"] if response["status"] == 200 else []
    lines = [
        f"{item.get('published_at')} {item.get('tag_name')} {item.get('name') or ''}\n"
        f"{(item.get('body') or '')[:400]}"
        for item in items
    ]
    return _result(source, "\n\n".join(lines) or "No releases found.")


def hn_search(query: str) -> dict[str, Any]:
    source = f"https://hn.algolia.com/?type=story&q={quote_plus(query)}"
    try:
        response = requests.get(
            "https://hn.algolia.com/api/v1/search",
            params={"query": query, "tags": "story", "hitsPerPage": 15},
            headers={"User-Agent": "repo-scout/0.1"},
            timeout=config.GITHUB_REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        hits = response.json().get("hits", [])
    except (requests.RequestException, ValueError) as exc:
        return _result(source, f"Search unavailable ({type(exc).__name__}).")

    lines, links = [], []
    for hit in hits:
        day = datetime.fromtimestamp(hit.get("created_at_i", 0), tz=timezone.utc).date()
        item = f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
        lines.append(
            f"{day} | {hit.get('title')} | {hit.get('points')} points, "
            f"{hit.get('num_comments')} comments | {item} | links to {hit.get('url') or '(text post)'}"
        )
        links += [item] + ([hit["url"]] if hit.get("url") else [])
    return _result(source, "\n".join(lines) or "No results.", links)


def repo_search(client: GitHubClient, query: str) -> dict[str, Any]:
    source = f"https://github.com/search?type=repositories&q={quote_plus(query)}"
    response = client.search_repositories(query, per_page=10)
    lines = [
        f"{item['full_name']} | {item.get('stargazers_count')} stars | created "
        f"{(item.get('created_at') or '')[:10]} | {item.get('description') or ''}"
        for item in (response["data"] or {}).get("items", [])
    ]
    return _result(source, "\n".join(lines) or "No results.")


def run_lookup(client: GitHubClient, full_name: str, action: str, argument: str) -> dict[str, Any]:
    try:
        if action == "readme":
            return readme(client, full_name)
        if action == "releases":
            return releases(client, full_name)
        if action == "open_page":
            return open_page(argument)
        if action == "hn_search":
            return hn_search(argument)
        return repo_search(client, argument)
    except GitHubClientError as exc:
        return _result("", f"Lookup failed: {str(exc)[:200]}")
