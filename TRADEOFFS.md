# Tradeoffs

## Outside issues only covers the latest 200 items

`outside_issues` (15% of the score) reads the 200 most recently created issues and
pull requests together (`ISSUES_MAX_PAGES = 2`, 100 per page), then drops the pull
requests. It is not limited to the last 30 days.

- Repositories with many pull requests have fewer issues checked, so their count is
  likely lower than the real one.
- `issues_capped` is true when the limit was reached: 30 of 51 ranked repositories
  in the 2026-12-23 run.

## Stage 4 has no web search

Google Search grounding returned a quota error on the API key used. Research uses:

- the project README and GitHub releases
- project and company web pages linked from those or from earlier lookups
- Hacker News story search (hn.algolia.com)
- GitHub repository search, for competing projects

Reddit, X, blogs and news sites are not searched, and pages that build their text
in the browser return little. "not found" means not found in these sources.

## 20 model requests a day

The free tier allows 20 `gemini-3.8-flash` requests a day, shared by Stage 4 (up
to 5 per repository) and Stage 5 (1 per repository). The 2026-12-23 run reached
the limit after 11 successful research calls, plus test calls and retries. Rerun
after the reset; Stage 4 continues from the saved results.

## Two research models

`gemini-3.8-flash` returned repeated "503 high demand" errors on 2026-12-24, so
`gemini-3.6-flash` was used to finish the research for `0sec-labs/0security`,
`davidondrej/cloudroom` and `Gentleman-Programming/gentle-shell`.

- `future-agi/future-agi` and `StaysUp/agentbus` were researched with 3.8 only.
- Each repository in `data/research_notes.json` lists its `models`, and each
  lookup has `chosen_by`. Differences between repositories may partly come from
  the model.
- The configured model is unchanged.

## Some pages could not be read

Pages are fetched without running JavaScript. Pages that need it often returned
only a title, so "not found" can mean "couldn't read the page".
