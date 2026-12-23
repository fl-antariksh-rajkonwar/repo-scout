# Tradeoffs

## Outside issues only covers the latest 200 items

`outside_issues` (15% of the score) reads the 200 most recently created issues and
pull requests together (`ISSUES_MAX_PAGES = 2`, 100 per page), then drops the pull
requests. It is not limited to the last 30 days.

- Repositories with many pull requests have fewer issues checked, so their count is
  likely lower than the real one.
- `issues_capped` is true when the limit was reached: 30 of 51 ranked repositories
  in the 2026-12-23 run.
