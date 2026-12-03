# How `docs/index.html` was made

- Input: a 3-month-old codebase built mostly by AI coding agents (219 spec files, ~1,200 test files). Contract names are replaced with `contract-NNN` (`--redact`) because the codebase is private; every count is unchanged.
- Command (2026-12-03):
  `python3 -m revenant report <specs> <tests> --git <repo> --spec-depth 3 --drift-csv docs/drift.csv --redact --out docs/index.html`
- `docs/drift.csv`: the same audit re-run on five past commits (2026-09-29 → 2026-11-21, two-week steps), one row per commit.
- The page has no JavaScript and no external assets, so it can be served as-is by GitHub Pages.
