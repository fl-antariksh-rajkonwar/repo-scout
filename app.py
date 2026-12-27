"""Stage 7: read-only page over the saved results.

Reads only files in data/. It makes no API calls, needs no keys and has no text
input. Run with: streamlit run app.py
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st

import config
from ranking import rank

WEIGHT_LABELS = {
    "stars_30d": "30-day stars",
    "commercial_potential": "Commercial potential (AI rating)",
    "outside_issues": "Outside issues",
    "problem_importance": "Problem importance (AI rating)",
    "commits_30d": "30-day commits",
    "contributors": "Contributors",
    "total_stars": "Total stars",
}
NOT_REVIEWED = "not reviewed"
REPO_URL = "https://github.com/fl-antariksh-rajkonwar/repo-scout"
BYLINE = (
    "Built by Antariksh Rajkonwar · [Website](https://antariksh.netlify.app/) · "
    "[LinkedIn](https://www.linkedin.com/in/antariksh-rajkonwar/) · "
    f"[Code]({REPO_URL})"
)
NAV_LINKS = (
    "[Top 5 and verdicts](#top-5) [Ranking](#ranking) [Limits](#limits) [Back to top](#top)"
)
# Keeps the link row under Streamlit's 3.75rem top bar while scrolling, and stops
# jumped-to headings from landing behind the two.
NAV_STYLE = """
<style>
[data-testid="stHeader"] { background: #FFFFFF; }
[data-testid="stLayoutWrapper"]:has(> .st-key-nav) {
  position: sticky; top: 3.75rem; z-index: 99; background: #FFFFFF;
  border-bottom: 1px solid #E6E6E9;
}
.st-key-nav [data-testid="stMarkdownContainer"] { margin-bottom: 0; }
.st-key-nav p { display: flex; flex-wrap: wrap; column-gap: 0.25rem; margin: 0; }
.st-key-nav a { display: inline-flex; align-items: center; min-height: 44px; padding: 0 0.25rem; }
h1[id="top"] { scroll-margin-top: 8rem; }
h2[id] { scroll-margin-top: 7rem; }
@media (max-width: 640px) { h2[id] { scroll-margin-top: 10rem; } }
</style>
"""
FIRST_LOOK = "First look, based on public information. Not tested hands-on."
VERDICT_LABELS = {"try": "worth using myself first"}
ROWS_SHOWN = 10


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def plain(text: Any) -> str:
    """Show saved text literally: no Markdown, images, HTML or math."""
    return re.sub(r"([\\`*_\[\]<>#|$~!])", r"\\\1", str(text or "")).replace("\n", " ")


def label(category: str) -> str:
    return category.replace("agent_", "").replace("_", " ")


def verdict_label(verdict: str) -> str:
    return VERDICT_LABELS.get(verdict, verdict)


def reset_weights() -> None:
    for key, value in config.SCORE_WEIGHTS.items():
        st.session_state[f"weight_{key}"] = round(value * 100)


def licence(repo: dict[str, Any]) -> str:
    name = repo.get("license")
    if not name:
        return "none found by GitHub"
    if name == "NOASSERTION":
        return "licence file not classified by GitHub"
    return f"[{plain(name)}]({repo['license_url']})" if repo.get("license_url") else plain(name)


def show_header(raw: dict, filtered: dict, scored: dict, research: dict) -> None:
    run_time = datetime.fromisoformat(load(config.RUN_DATE_PATH)["run_time"])
    st.title("repo-scout", anchor="top")
    st.html(NAV_STYLE)
    with st.container(key="nav"):
        st.markdown(NAV_LINKS)
    st.write("Finds recent AI agent tooling on GitHub, ranks it and researches the top five.")
    st.caption(BYLINE)
    st.caption(f"Run date: {run_time:%d %B %Y}. Saved results only; nothing on this page is live.")
    researched = sum(1 for item in research["repos"] if item.get("complete"))
    for column, (name, value) in zip(
        st.columns(4),
        [
            ("Found", raw["unique_repo_count"]),
            ("Kept", filtered["kept_count"]),
            ("Ranked", scored["ranked_count"]),
            ("Researched", researched),
        ],
    ):
        column.metric(name, value)


def show_ranking(repos: list[dict], verdicts: dict[str, str]) -> None:
    st.header("Ranking", anchor="ranking")
    with st.expander("Score weights"):
        st.caption("Weights are divided by their total. Changing them re-ranks every repository.")
        weights = {}
        for key, default in config.SCORE_WEIGHTS.items():
            st.session_state.setdefault(f"weight_{key}", round(default * 100))
            weights[key] = st.slider(WEIGHT_LABELS[key], 0, 100, step=5, key=f"weight_{key}") / 100
        st.button("Reset to default weights", on_click=reset_weights)
    if not any(weights.values()):
        st.warning("All weights are zero, so the saved order is shown.")

    categories = sorted({c for repo in repos for c in repo["matched_categories"]})
    chosen_categories = st.pills(
        "Category (none selected shows all)", categories, selection_mode="multi", format_func=label
    )
    chosen_verdicts = st.pills(
        "Verdict (none selected shows all)",
        ["try", "watch", "skip", NOT_REVIEWED],
        selection_mode="multi",
        format_func=verdict_label,
    )

    shown = [
        repo
        for repo in rank(repos, weights)
        if (not chosen_categories or set(chosen_categories) & set(repo["matched_categories"]))
        and (not chosen_verdicts or verdicts.get(repo["full_name"], NOT_REVIEWED) in chosen_verdicts)
    ]
    matched = len(shown)
    if not st.toggle(f"Show all {len(repos)}", key="show_all"):
        shown = shown[:ROWS_SHOWN]
    st.caption(f"Showing {len(shown)} of {matched} matching repositories ({len(repos)} ranked)")
    if not shown:
        st.info("No repository matches these filters.")
        return
    st.table(
        [
            {
                "Rank": repo["rank"],
                "Repository": f"[{plain(repo['full_name'])}]({repo['html_url']})",
                "Score": f"{repo['score']:.4f}",
                "30-day stars": f"{repo['stars_30d']:,.0f}"
                + (" (estimate)" if repo["stars_30d_is_estimate"] else ""),
                "Category": ", ".join(label(c) for c in repo["matched_categories"]),
                "Check the stars": plain("; ".join(repo["star_flags"])),
                "Licence": licence(repo),
            }
            for repo in shown
        ],
        hide_index=True,
    )


def show_research(entry: dict[str, Any]) -> None:
    if entry.get("manual_check"):
        check = entry["manual_check"]
        st.markdown(f"**Manual check.** {plain(check['note'])}")
        st.markdown(" · ".join(f"<{url}>" for url in check["links"]))
    for field, text in entry.get("correction", {}).items():
        st.markdown(f"**Correction, {plain(field.replace('_', ' '))}.** {plain(text)}")
    for number, item in enumerate(entry["lookups"], start=1):
        choice = f"{item['choice']} {item['argument']}".strip()
        source = item["source_url"]
        st.markdown(
            f"**{number}. {plain(choice)}** ({plain(item.get('chosen_by'))})\n\n"
            f"Why: {plain(item['reason'])}\n\n"
            f"Found: {plain(item['found'])}\n\n"
            + (f"Source: <{source}>" if source.startswith("http") else "Source: none")
        )
    st.markdown("**Model's summary, before any correction**")
    for field, text in entry.get("summary", {}).items():
        st.markdown(f"- {plain(field.replace('_', ' '))}: {plain(text)}")


def show_teardown(full_name: str) -> None:
    path = config.TEARDOWNS_DIR / f"{full_name.replace('/', '__')}.md"
    if not path.exists():
        st.write("No teardown saved.")
        return
    text = path.read_text(encoding="utf-8").split("\n", 1)[1]  # drop the title line
    text = re.sub(r"\[(original/[^\]]+)\]\([^)]*\)", r"`data/teardowns/\1`", text)
    text = text.replace("![", "[").replace("$", "\\$")  # no remote images, no math
    st.markdown(re.sub(r"^## ", "#### ", text, flags=re.MULTILINE))


def show_top(repos: list[dict], reviews: dict[str, dict], research: dict) -> None:
    st.header("Top 5", anchor="top-5")
    st.caption("The five researched repositories, in default-weight order.")
    entries = {item["full_name"]: item for item in research["repos"]}
    top = repos[: config.TOP_N_RESEARCH]
    for tab, repo in zip(st.tabs([r["full_name"].split("/")[1] for r in top]), top):
        name = repo["full_name"]
        review = reviews.get(name, {})
        with tab:
            st.subheader(f"{repo['rank']}. {name}")
            st.markdown(f"<{repo['html_url']}> · Licence: {licence(repo)}")
            with st.container(border=True):
                if review.get("verdict") or review.get("reason"):
                    st.caption(FIRST_LOOK)
                    st.markdown(f"**My verdict:** {plain(verdict_label(review.get('verdict') or 'not given'))}")
                    st.markdown(f"**Why:** {plain(review.get('reason') or 'not given')}")
                    if review.get("what_would_change_my_mind"):
                        st.markdown(
                            "**What would change my mind:** "
                            + plain(review["what_would_change_my_mind"])
                        )
                else:
                    st.markdown("**Not reviewed yet**")
            st.caption("Teardown: written by an AI model, then corrected where listed.")
            show_teardown(name)
            with st.expander("Research log"):
                if name in entries:
                    show_research(entries[name])
                else:
                    st.write("No research saved.")


def show_limits(repos: list[dict]) -> None:
    capped = sum(1 for repo in repos if repo["issues_capped"])
    st.header("Limits", anchor="limits")
    st.markdown(
        f"""
- **AI judgments are in the score.** Two ratings from an AI model carry 35% of the default weight.
- **Outside issues** come from the latest 200 issues and pull requests; {capped} of {len(repos)}
  repositories hit that limit, so their counts are likely low.
- **No country filter.**
- **Only sees public code,** so it misses companies that sell closed products.
- **No web search.** Research used READMEs, releases, project web pages, Hacker News and GitHub
  search. Pages that need JavaScript often returned only a title, so "not found" can mean
  "couldn't read the page".
- **Two research models** were used, because one was overloaded and allows 20 requests a day.
- **A wrong licence claim.** The `StaysUp/agentbus` teardown first said the project had no
  open-source licence. GitHub reports `NOASSERTION` when it cannot classify a licence file, and
  that value reached the model as if it were the licence. A claim-by-claim check against sources
  caught it: the repository's licence file is the Functional Source License 1.1, ALv2 Future
  License.
- **Teardowns can still be wrong.** They were checked against their sources and corrected by an
  AI coding assistant, which is not an independent human review.
"""
    )
    st.caption(f"More detail in [TRADEOFFS.md]({REPO_URL}/blob/main/TRADEOFFS.md).")


def main() -> None:
    st.set_page_config(page_title="repo-scout", layout="wide")
    raw, filtered = load(config.RAW_REPOS_PATH), load(config.FILTERED_REPOS_PATH)
    scored, research = load(config.SCORED_REPOS_PATH), load(config.RESEARCH_NOTES_PATH)
    reviews = {r["full_name"]: r for r in load(config.REVIEWS_PATH)["reviews"]}
    verdicts = {name: r["verdict"] for name, r in reviews.items() if r.get("verdict")}
    repos = scored["repos"]

    show_header(raw, filtered, scored, research)
    show_top(repos, reviews, research)
    show_ranking(repos, verdicts)
    show_limits(repos)
    st.caption(BYLINE)


main()
