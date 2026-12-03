# How `docs/index.html` was made

- Input: a 3-month-old codebase built mostly by AI coding agents (219 spec files, ~1,200 test files). Contract names are replaced with `contract-NNN` (`--redact`) because the codebase is private; every count is unchanged.
- Command (2026-12-03):
  `python3 -m revenant report <specs> <tests> --git <repo> --spec-depth 3 --drift-csv docs/drift.csv --redact --out docs/index.html`
- `docs/drift.csv`: the same audit re-run on five past commits (2026-09-29 → 2026-11-21, two-week steps), one row per commit.
- The page has no JavaScript and no external assets, so it can be served as-is by GitHub Pages.

# How `docs/haunted/index.html` was made

- Input: this repository's own `.kiro/specs` (5 features, 132 acceptance criteria) and `tests/`.
- Command (2026-12-04, at commit 68e51c6): `python3 -m revenant haunt . --out docs/haunted/index.html`
- One tombstone per ghost criterion (no test cites it); expired criteria get a candle with their age in days. The headline is the same as `python3 -m revenant kiro .`.
- `docs/index.html` links to it from its lead line (one hand-added link; the rest of that page is unchanged `revenant report` output).

- 2026-12-04: the dark "haunted report" band near the top of `docs/index.html` (haunt-band) and the source links in its lead line and footer were added by hand (HTML/CSS only); the audit figures in that file are unchanged.
