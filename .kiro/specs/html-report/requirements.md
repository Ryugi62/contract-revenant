# Requirements — html-report

## Introduction

`revenant report` turns one audit into a single self-contained HTML page (no JavaScript, no external CSS/fonts/images) so that a team can open it in a browser, attach it to a PR, or host it as a static page (e.g. GitHub Pages). The page answers one question first: **how many of your contracts can you no longer trust?** It reuses the existing `audit()` result and, optionally, the CSV written by `revenant drift-curve`.

## Glossary
Contract, TestFile, Ghost citation, Verified, Expired, Expiry gap — same meaning as root `SPEC.md`.
Untrusted = ghost + expired.

## Requirements

### Requirement 1 — First screen
1. WHEN the report is rendered, THE SYSTEM SHALL put a single headline sentence first in the page body (preceded only by a one-line tool name saying what is measured) that states the untrusted count, the total count and the untrusted percentage (one decimal), e.g. `58 of 207 contracts (28.0%) can no longer be trusted`.
2. WHEN the report is rendered, THE SYSTEM SHALL show five figures — Contracts, Ghost contracts, Trusted, Expired, Median expiry gap (days) — each with the same definition sentence as SPEC.md.
4. WHEN the report is rendered and the total is above 0, THE SYSTEM SHALL show, directly under the headline, one horizontal bar split into three states — Trusted (verified and not expired), Expired, Ghost — each with its own colour, count and percentage label, segment widths proportional to the counts.
3. WHEN the total is 0, THE SYSTEM SHALL render `0 of 0 contracts (0.0%)` and a note that no contracts were found, without error.

### Requirement 2 — Lists
1. WHEN expired contracts exist, THE SYSTEM SHALL list them in a table sorted by expiry gap descending, with columns Contract and Gap (days).
2. WHEN ghost contracts exist, THE SYSTEM SHALL list them sorted by name.
3. WHEN a list is empty, THE SYSTEM SHALL show the sentence `None.` instead of an empty table.

### Requirement 3 — Safety and portability
1. THE SYSTEM SHALL HTML-escape every contract name and title so that a name like `<script>` appears as text.
2. THE SYSTEM SHALL produce a page with no `<script>` element and no `http://` or `https://` resource reference.
3. WHEN `--redact` is given, THE SYSTEM SHALL replace each contract name with `contract-NNN` (stable order by original name) so that reports can be shared without leaking internal names; counts SHALL stay identical.

### Requirement 4 — Drift curve
1. WHEN a drift-curve CSV (header `commit_hash,commit_date,ghost_count,expired_count`) is supplied, THE SYSTEM SHALL draw an inline SVG chart with one point per row in file order and label the first and last commit dates.
2. WHEN no CSV is supplied or it has no data rows, THE SYSTEM SHALL omit the chart section.
3. WHEN the chart is drawn, THE SYSTEM SHALL append the current audit as a final point labelled `now` and write the last value of each line next to its end, so the chart and the figures above agree.

### Requirement 5 — CLI
1. WHEN the user runs `revenant report SPECS TESTS --out FILE [--git REPO] [--loose] [--spec-depth N] [--drift-csv CSV] [--title T] [--redact]`, THE SYSTEM SHALL write the page to FILE and print the headline sentence to stdout, exit 0.
2. WHEN SPECS or TESTS is not a directory, THE SYSTEM SHALL print an error to stderr and exit 2 without writing FILE.

### Requirement 6 — Architecture
1. THE SYSTEM SHALL implement page rendering as a pure function in `revenant/application/html_report.py` with no file-system, subprocess or io import; CSV file reading happens in the CLI/adapters layer.
