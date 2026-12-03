# Requirements Document

## Introduction

The haunted-report feature adds a `haunt` subcommand to Contract Revenant. Running `python3 -m revenant haunt <repo> --out report.html [--commits N]` produces a single self-contained HTML file that makes the gap between passing tests and unproven acceptance criteria immediately visible. The report contains five sections: a hero line summarising ghost criteria, a graveyard of tombstones for each ghost criterion, a candles list of expired criteria with drift age, an inline SVG drift curve across the last N commits, and an "how to exorcise" guide. Two Kiro hooks accompany the feature: one that re-audits on every requirements.md save, and one that lets the agent exorcise ghosts on demand.

The report renderer is a pure function in `application/`; file I/O lives exclusively in `cli`; `domain/` gains no new OS, subprocess, pathlib, or network imports. Dependency direction remains domain ← application ← adapters ← cli.

## Glossary

- **Contract**: A single SPEC file, identified by its filename without the `.md` extension. Attributes: `name`, `changed_at` (last-modified epoch seconds).
- **TestFile**: A single test file. Attributes: `name`, `text`, `changed_at`.
- **Citation**: The contract name appearing in a test file body at a word boundary (characters immediately before and after the name are not alphanumeric, `_`, or `-`).
- **GhostCriterion**: An acceptance criterion that no test file cites. Specifically an individual Kiro criterion (e.g. `feature#1.2`) for which no TestFile contains the full criterion name as a Citation.
- **ExpiredCriterion**: A verified criterion whose `changed_at` is later than the `changed_at` of every TestFile that cites it.
- **ExpiryGap**: For an ExpiredCriterion, `criterion.changed_at − max(citing_test.changed_at)` converted to whole days.
- **CriterionText**: The first 90 characters of the criterion's sentence as written in requirements.md, stripped of leading list markers.
- **DriftCurve**: An inline SVG line chart showing `ghost_count` and `expired_count` over the last N commits.
- **HeroLine**: The single summary sentence rendered at the top of the report: "G of N acceptance criteria are ghosts (P%)".
- **HauntRenderer**: The pure function in `application/` that accepts structured data and returns an HTML string.
- **HauntAdapter**: The component in `adapters/` that reads Kiro spec files, test files, and git history, then produces the structured data consumed by HauntRenderer.
- **ExorciseHook**: The user-triggered Kiro hook that lists ghost criteria and writes or tags tests to cover them.
- **SaveHook**: The Kiro hook that runs the kiro audit whenever a `requirements.md` file is saved.

## Requirements

### Requirement 1: CLI entry point

**User Story:** As a developer, I want to run `python3 -m revenant haunt <repo> --out report.html [--commits N]` from any shell, so that I get a self-contained HTML audit report without further setup.

#### Acceptance Criteria

1. WHEN the user runs `python3 -m revenant haunt <repo> --out <path>`, THE CLI SHALL load contracts from `<repo>/.kiro/specs/*/requirements.md`, load test files from `<repo>`, compute ghost and expired criteria, render the HTML report, and write the result to `<path>`.
2. WHEN `--commits N` is omitted, THE CLI SHALL default to the last 10 commits for the drift curve.
3. WHEN `--commits N` is provided with a positive integer N, THE CLI SHALL use exactly N commits for the drift curve.
4. IF `<repo>` does not exist or is not a directory, THEN THE CLI SHALL exit with a non-zero status code and print a human-readable error message to stderr.
5. IF `<path>` cannot be written (permission denied or missing parent directory), THEN THE CLI SHALL exit with a non-zero status code and print a human-readable error message to stderr.
6. THE CLI SHALL write the rendered HTML string produced by HauntRenderer to `<path>` and perform no other HTML construction.

### Requirement 2: Self-contained HTML output

**User Story:** As a developer, I want the report to be a single offline-readable file, so that I can share it by email or archive it without a server.

#### Acceptance Criteria

1. THE HauntRenderer SHALL return a valid HTML string that contains all CSS inline, requires no external stylesheets, scripts, or fonts, and renders correctly in a browser with no network access.
2. THE HauntRenderer SHALL use only inline SVG for charts; THE HauntRenderer SHALL NOT use `<canvas>`, `<img src="…">`, or any external chart library reference.
3. THE HauntRenderer SHALL NOT include any `<script>` elements; the report SHALL be fully readable without JavaScript.
4. THE HauntRenderer SHALL apply the dark palette: background `#0d0f14`, surface `#1a1d26`, border `#2e3245`, body text `#c8cdd8`, heading text `#e8ecf4`, accent `#7c5cbf`, ghost indicator `#9e6b4a`, expired indicator `#e0b04a` (candle flame; was moss green `#5a8a6e`, which the live report uses for "trusted" — revised 2026-12-04).
5. THE HauntRenderer SHALL ensure every text/background colour pair meets WCAG AA contrast (≥ 4.5 : 1 for normal text, ≥ 3 : 1 for large text).
6. WHEN a user's browser signals `prefers-reduced-motion: reduce`, THE HauntRenderer SHALL replace any animated element with an instant state change via a `@media (prefers-reduced-motion: reduce)` CSS rule that sets `animation: none` and `transition: none`.

### Requirement 3: Hero line

**User Story:** As a developer, I want to see the ghost count and total at a glance, so that I immediately understand how many criteria are unproven.

#### Acceptance Criteria

1. THE HauntRenderer SHALL render the HeroLine as the first visible element of the report body, before all other sections.
2. THE HauntRenderer SHALL render the HeroLine text as "G of N acceptance criteria are ghosts (P%)" where G is the ghost count, N is the total criterion count, and P is `G / N * 100` rounded to one decimal place.
3. THE HauntRenderer SHALL render, immediately after the HeroLine, the number of test files scanned in the form "T test files scanned" (the old wording "T tests found" read as a test-case count and understated the gap).
4. WHEN the total criterion count N is zero, THE HauntRenderer SHALL render the HeroLine as "0 of 0 acceptance criteria are ghosts (0.0%)" without dividing by zero.

### Requirement 4: Graveyard section

**User Story:** As a developer, I want to see each ghost criterion as a tombstone grouped by feature, so that I can identify exactly which criteria need tests.

#### Acceptance Criteria

1. THE HauntRenderer SHALL render one tombstone element for each GhostCriterion, displaying the criterion id and CriterionText.
2. THE HauntRenderer SHALL group tombstones by feature name, with each group labelled by its feature name.
3. THE HauntRenderer SHALL order feature groups alphabetically by feature name.
4. THE HauntRenderer SHALL order tombstones within a group by criterion id in ascending lexicographic order.
5. WHEN there are no GhostCriteria, THE HauntRenderer SHALL render the graveyard section with the message "No ghosts — all criteria are cited by at least one test."
6. THE HauntRenderer SHALL truncate CriterionText to at most 90 characters, appending "…" when the original text exceeds 90 characters.
7. THE HauntRenderer SHALL HTML-escape all CriterionText before inserting it into the output, replacing `&` with `&amp;`, `<` with `&lt;`, `>` with `&gt;`, and `"` with `&quot;`.

### Requirement 5: Criterion text preservation in the adapter

**User Story:** As a developer, I want each criterion's raw sentence text to be available in the structured data, so that the renderer can display tombstone previews without re-parsing the file.

#### Acceptance Criteria

1. THE HauntAdapter SHALL parse each acceptance criterion line from `requirements.md` and record the full criterion sentence text alongside the criterion id and `changed_at` value.
2. WHEN a criterion line begins with a list marker (e.g., `1.`, `1.1`), THE HauntAdapter SHALL strip the marker and leading whitespace before storing CriterionText.
3. THE HauntAdapter SHALL store CriterionText as the full sentence with no length truncation; truncation is the renderer's responsibility.

### Requirement 6: Candles list (expired criteria)

**User Story:** As a developer, I want to see expired criteria with their drift age, so that I know which previously-tested contracts have since changed without being re-verified.

#### Acceptance Criteria

1. THE HauntRenderer SHALL render one entry per ExpiredCriterion showing the criterion id, CriterionText (truncated and escaped per Requirement 4 rules), and ExpiryGap in whole days.
2. THE HauntRenderer SHALL label the ExpiryGap value with the unit "days" (e.g., "14 days").
3. THE HauntRenderer SHALL order candle entries by ExpiryGap descending (longest gap first).
4. WHEN there are no ExpiredCriteria, THE HauntRenderer SHALL render the candles section with the message "No expired criteria."

### Requirement 7: Drift curve

**User Story:** As a developer, I want an inline SVG chart of ghost and expired counts over the last N commits, so that I can see whether contract health is improving or degrading.

#### Acceptance Criteria

1. THE HauntRenderer SHALL render one inline SVG line chart showing ghost count and expired count as separate lines across N data points (one per commit), where N is supplied by the caller.
2. THE HauntRenderer SHALL draw the ghost line using colour `#9e6b4a` and the expired line using colour `#e0b04a`, dashed (revised 2026-12-04, see Requirement 14).
3. THE HauntRenderer SHALL render axes and axis labels; axis label text SHALL meet WCAG AA contrast (≥ 4.5 : 1) against the chart background.
4. WHEN N is 1 or fewer data points are available, THE HauntRenderer SHALL render the chart with the available data points and SHALL NOT raise an error or omit the section.
5. THE HauntRenderer SHALL accept a list of `CommitResult` values (reusing the existing `CommitResult` dataclass from `application/drift.py`) as the data source for the drift curve.
6. THE HauntAdapter SHALL compute the drift curve data by running the Kiro adapter audit at each of the last N commits using git, producing one `CommitResult` per commit in chronological order.

### Requirement 8: "How to exorcise" guide

**User Story:** As a developer, I want an in-report guide on how to fix ghost citations, so that I can act without consulting external documentation.

#### Acceptance Criteria

1. THE HauntRenderer SHALL render a visually distinct box containing the exorcise guide after the drift curve section.
2. THE HauntRenderer SHALL include in the guide box the instruction: add `Validates: Requirements <criterion_id>` and `Feature: <feature_name>` tags to a test that genuinely checks the criterion, or let Kiro do it — the `PostTaskExec` Ghost guard hook after each spec task, or `#exorcise` (manual steering file) in chat on demand. The guide SHALL NOT mention a manual hook button (Kiro 1.4 has none). (Revised 2026-12-03.)
3. THE HauntRenderer SHALL render the guide box using the accent colour `#7c5cbf` as a border or highlight, distinguishing it from the surface colour `#1a1d26`.

### Requirement 9: HauntRenderer is a pure function

**User Story:** As a developer, I want the renderer to be a pure function, so that I can unit-test it without touching the filesystem or running git.

#### Acceptance Criteria

1. THE HauntRenderer SHALL accept only plain Python data as input (counts, lists of dataclass instances, strings) and return an HTML string; THE HauntRenderer SHALL NOT read files, run subprocesses, or make network calls.
2. THE HauntRenderer SHALL be importable from `revenant.application` without side effects.
3. THE HauntRenderer SHALL be located in `revenant/application/` and SHALL NOT import from `revenant.adapters` or `revenant.cli`.

### Requirement 10: HTML injection safety

**User Story:** As a developer, I want criterion text to be safely escaped, so that a malicious criterion sentence cannot inject HTML into the report.

#### Acceptance Criteria

1. THE HauntRenderer SHALL HTML-escape all string values derived from external sources (criterion text, feature names, criterion ids) before inserting them into the HTML output.
2. WHEN a criterion sentence contains the characters `<`, `>`, `&`, or `"`, THE HauntRenderer SHALL render those characters as their HTML entities (`&lt;`, `&gt;`, `&amp;`, `&quot;`) in the output HTML source.
3. THE test suite SHALL include at least one test case where a criterion text containing `<script>alert(1)</script>` is passed to HauntRenderer and the test asserts the literal string `<script>` does NOT appear in the output.

### Requirement 11: Kiro hooks

**User Story:** As a developer, I want automated hooks so that the audit reruns on every spec save and I can trigger ghost exorcism from within the agent, so that I never forget to check coverage after editing requirements.

#### Acceptance Criteria

1. THE SaveHook SHALL be configured as a `PostFileSave` Kiro hook with a matcher regex that matches the pattern `\.kiro/specs/.*/requirements\.md`.
2. WHEN a `requirements.md` file is saved, THE SaveHook SHALL run `python3 -m revenant kiro .` in the workspace root so that newly added criteria appear as ghost citations immediately.
3. THE ExorciseHook SHALL be configured as a `PostTaskExec` Kiro hook with an agent action, so it fires after every spec task (Kiro 1.4 has no manual hook trigger; on-demand exorcism lives in the manual steering file `.kiro/steering/exorcise.md`). (Revised 2026-12-03.)
4. WHEN triggered, THE ExorciseHook SHALL read the finished task's `_Requirements_` line, first run `python3 -m revenant kiro . --list` to enumerate current ghost criteria, then for each ghost criterion either write a focused test that genuinely checks the criterion or add `Validates: Requirements <criterion_id>` and `Feature: <feature_name>` tags to an existing test that genuinely checks the criterion, and SHALL NOT add tags to a test that does not check the criterion.
5. WHEN the ExorciseHook completes, THE ExorciseHook SHALL rerun `python3 -m revenant kiro .` and report the before and after ghost counts to the user.

### Requirement 12: Architecture purity

**User Story:** As a developer, I want the new code to follow the existing clean architecture rules, so that the domain layer stays testable in isolation and the dependency graph stays acyclic.

#### Acceptance Criteria

1. THE HauntRenderer (in `revenant/application/`) SHALL NOT import `os`, `subprocess`, `pathlib`, or any network library.
2. THE HauntAdapter (in `revenant/adapters/`) SHALL NOT import from `revenant.application.haunt` or `revenant.cli`.
3. THE CLI (`revenant/cli.py`) SHALL be the only module that calls both HauntAdapter and HauntRenderer, wires the data, and writes the output file.
4. THE existing `test_purity.py` suite SHALL continue to pass after the haunted-report implementation is added, confirming that `revenant/domain/` contains no new I/O imports.

### Requirement 13: A long report stays navigable

**User Story:** As a developer opening a report with ~100 ghosts, I want the page to stay a few screens long and every section one tap away, so that I reach the exorcise guide without scrolling past every tombstone. (Added 2026-12-04 after a walk-through measured the haunted report of this repo at 17.7 phone screens.)

#### Acceptance Criteria

1. THE HauntRenderer SHALL render each feature group of the graveyard as a `<details>` element, collapsed by default, whose `<summary>` reads "<feature> — K ghosts" (K = ghosts in that feature).
2. THE HauntRenderer SHALL render, directly after the HeroLine section, a jump list with one in-page link each to the Graveyard, Candles, Drift Curve and How to Exorcise Ghosts sections.
3. THE HauntRenderer SHALL render a "Back to top" link (`href="#top"`, `aria-label="Back to top"`) fixed to the bottom-right corner of the viewport, working without JavaScript.
4. THE HauntRenderer SHALL draw each tombstone as a headstone — rounded top corners and square bottom corners — and lay tombstones out in a responsive grid.

### Requirement 14: The report agrees with itself and leads to a run

**User Story:** As a judge or developer reading the haunted report, I want every section to tell the same story and the page to show me how to run it on my repo, so that I trust the numbers and know my next step. (Added 2026-12-04 after three independent UX reviews found the candles saying "No expired criteria" while the drift curve's newest point showed 9 expired, no path to the source repository, and epitaphs cut off at 90 characters with no way to read them.)

#### Acceptance Criteria

1. THE HauntAdapter SHALL compute each drift-curve point with per-line change times (`git blame` at that commit), the same rule the report uses, so that for a clean working tree the newest point's ghost and expired counts equal the report's.
2. THE HauntRenderer SHALL print the newest point's ghost and expired counts as text in the drift curve, give the SVG `role="img"` with an `aria-label` stating those counts, and draw the expired line dashed so the two lines differ without colour.
3. WHEN a CriterionText is truncated, THE HauntRenderer SHALL also render the full text in a nested `<details>` element whose summary reads "Read all", working without JavaScript.
4. THE HauntRenderer SHALL order criteria within a feature by their numeric parts (1.6 before 2.1 before 10.1).
5. THE HauntRenderer SHALL end the page with a footer that links to the source repository `https://github.com/Ryugi62/contract-revenant` and shows the command that produces the report (`python3 -m revenant haunt . --out report.html`).
6. THE HauntRenderer SHALL colour expired criteria with a candle-flame hue distinct from the ghost hue and from green, with text contrast of at least 4.5:1 on the page background.
7. THE HauntRenderer SHALL render, inside the HeroLine section directly under the ghost line, one primary action linking to the source repository and to the footer's run command (`#run`).
