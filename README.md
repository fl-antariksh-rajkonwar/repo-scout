# repo-scout

Finds recent AI agent tooling on GitHub, ranks it, researches the top five and shows the
results on a read-only page.

## What it looks like

Live page: <https://repo-scout-antariksh.streamlit.app/>

Free hosting. If it is asleep, click the wake-up button.

![Page title, section links, byline and the four counts](docs/page-top.png)

*The top of the page: how many repositories were found, kept, ranked and researched.*

![Verdict box for davidondrej/cloudroom](docs/verdict.png)

*A verdict: what I would do, why, and what would change my mind.*

![Ranking filters and the top 10 table](docs/ranking.png)

*The ranking: adjustable weights, filters and star-pattern flags.*

## How it works

| Stage | What happens | Uses |
|---|---|---|
| 1. Search | Recent, active repositories in six categories | GitHub API |
| 2. Filter | Rules drop forks, lists, tutorials and non-code; keep 60 | Code only |
| 3. Score | Metrics, star-pattern flags, an AI relevance check and two AI ratings | GitHub, Gemini |
| 4. Research | The model picks up to 4 lookups per repository for the top 5 | GitHub, web pages, Hacker News, Gemini |
| 5. Teardown | One model call per repository, with sources | Gemini |
| 6. Review | Fill in `data/reviews.json`: verdict (try, watch or skip), reason, what would change it | A person |
| 7. Page | Ranking with adjustable weights, teardowns and research logs | Saved files only |

In the saved run of 23 December 2026: 198 found, 60 kept, 51 ranked, 5 researched.

## Run the page

No keys are needed.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py --server.address localhost
```

`python3 ranking.py` checks that the default weights reproduce the saved ranking.

## Run the pipeline

Copy `.env.example` to `.env`, add a GitHub token and a Gemini API key, then:

```bash
.venv/bin/python run.py stage1   # then stage2, stage3, stage4, stage5
```

A saved run date (`data/run_date.json`) keeps reruns on the same date windows. To start a new
run, delete it, `data/raw_repos.json` and `cache/github/`.

## AI-generated and human-reviewed

| Part | Who produced it |
|---|---|
| Search, filter, metrics, star flags, score arithmetic | Code |
| Relevance check, problem importance and commercial potential ratings (35% of the score) | AI, not reviewed |
| Research lookups, findings and summaries | AI |
| Teardowns | AI |
| Teardown corrections and `correction` notes in the research log | AI coding assistant, checking claims against sources |
| `manual_check` note for `StaysUp/agentbus` | Person |
| Verdicts in `data/reviews.json` | Drafted with AI help from the saved research, then reviewed and accepted by me. The part of the `future-agi` reason about its website going down and coming back is my own observation |

The uncorrected teardowns are in `data/teardowns/original/`. See [TRADEOFFS.md](TRADEOFFS.md)
for known limits.
