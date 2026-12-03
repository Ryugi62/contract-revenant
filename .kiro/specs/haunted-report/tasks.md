# Implementation Plan: Haunted Report

## Overview

Add a `haunt` subcommand that produces a self-contained HTML audit report. Work proceeds test-first: each sub-task writes the failing test before the minimum implementation that makes it pass. All five sections (hero, graveyard, candles, drift curve, exorcise guide) live in `application/haunt.py` as a pure renderer; file and git I/O are confined to `adapters/haunt_data.py`; the CLI wires both together in `cli.py`.

## Tasks

- [x] 1. Add data models and failing tests for them
  - [x] 1.1 Write failing tests for `CriterionDetail`, `GhostEntry`, `ExpiredEntry`, and `HauntData` dataclasses
    - Create `tests/test_haunt_renderer.py`; import the four dataclasses from `revenant.application.haunt` and assert their fields exist and are constructible with the documented types
    - Tests must fail (ImportError) before any implementation
    - _Requirements: 9.2, 12.1_
  - [x] 1.2 Implement the four dataclasses in `revenant/application/haunt.py`
    - Add `CriterionDetail(id, feature, text, changed_at)`, `GhostEntry(detail)`, `ExpiredEntry(detail, gap_days)`, `HauntData(total_criteria, ghost_entries, expired_entries, test_count, drift_data)`
    - Import `CommitResult` from `revenant.application.drift` for the `drift_data` type
    - No I/O imports; stdlib `dataclasses` only
    - _Requirements: 9.1, 12.1_

- [x] 2. Implement HTML utility functions and their tests
  - [x] 2.1 Write failing tests for `html_escape` and `truncate_text`
    - In `tests/test_haunt_renderer.py`, add tests: `html_escape` on `&`, `<`, `>`, `"` → entities; `truncate_text` on text ≤ 90 chars (unchanged), > 90 chars (cut + `…`)
    - Include the XSS test: input `<script>alert(1)</script>` must not appear unescaped in output
    - _Requirements: 4.6, 4.7, 10.1, 10.2, 10.3_
  - [x] 2.2 Implement `html_escape` and `truncate_text` in `revenant/application/haunt.py`
    - `html_escape`: replace `&` first, then `<`, `>`, `"`
    - `truncate_text(text, max_len=90)`: return `text[:90] + "…"` when `len(text) > 90`
    - _Requirements: 4.6, 4.7, 10.2_
  - [ ]* 2.3 Write property-based test for HTML escaping
    - **Property 16: HTML escaping for criterion text**
    - **Validates: Requirements 4.7, 10.1, 10.2**
    - Use Hypothesis `@given(text=st.text())` to assert that `html_escape(t)` never contains bare `<`, `>`, unescaped `&`, or bare `"`
  - [ ]* 2.4 Write property-based test for truncation
    - **Property 15: Text truncation at 90 characters**
    - **Validates: Requirements 4.6**
    - Use Hypothesis `@given(text=st.text())` to assert truncated output is ≤ 91 chars (90 + `…`) and that the first 90 chars match the input

- [x] 3. Implement `render_haunt_report` and its structural tests
  - [x] 3.1 Write failing tests for `render_haunt_report` overall structure
    - In `tests/test_haunt_renderer.py`, build a minimal `HauntData` and call `render_haunt_report`; assert the return is a `str`, starts with `<!DOCTYPE html>`, contains `<html`, and includes all eight palette colours in the CSS
    - Assert the `@media (prefers-reduced-motion: reduce)` block with `animation: none` is present
    - Assert no `<script>` tag appears anywhere in the output
    - _Requirements: 2.1, 2.3, 2.4, 2.6, 9.1_
  - [x] 3.2 Implement the CSS and HTML skeleton in `render_haunt_report`
    - Return a complete `<!DOCTYPE html>…</html>` string with inline `<style>` block containing all eight CSS custom properties and the reduced-motion media query
    - Build the string with list concatenation and `"".join()`; no external libraries
    - _Requirements: 2.1, 2.3, 2.4, 2.6_
  - [ ]* 3.3 Write property-based test: HTML is self-contained
    - **Property 2: HTML is self-contained**
    - **Validates: Requirements 2.1**
    - Use Hypothesis to generate `HauntData` and assert the output contains no `<link`, `<script src`, `<img src="http`, or `@import`
  - [ ]* 3.4 Write property-based test: no JavaScript in output
    - **Property 4: No JavaScript in output**
    - **Validates: Requirements 2.3**
    - Use Hypothesis to generate `HauntData` and assert `<script` does not appear in the output
  - [ ]* 3.5 Write property-based test: color palette consistency
    - **Property 5: Color palette consistency**
    - **Validates: Requirements 2.4**
    - Use Hypothesis to generate `HauntData` and assert all eight hex colours appear in the output

- [x] 4. Implement hero section and its tests
  - [x] 4.1 Write failing tests for the hero section
    - Assert hero line text is `"{G} of {N} acceptance criteria are ghosts ({P}%)"` for a sample input
    - Assert test count line `"{T} tests found"` appears immediately after
    - Assert the zero-criteria edge case renders `"0 of 0 acceptance criteria are ghosts (0.0%)"` without raising
    - Assert the hero section appears before graveyard, candles, and drift curve in the HTML string (use `str.index`)
    - _Requirements: 3.1, 3.2, 3.3, 3.4_
  - [x] 4.2 Implement the hero `<section class="hero">` in `render_haunt_report`
    - Compute `P = round(100 * G / N, 1) if N > 0 else 0.0`
    - Render hero line and test count inside the section; place the section before all others
    - _Requirements: 3.1, 3.2, 3.3, 3.4_
  - [ ]* 4.3 Write property-based test for hero percentage calculation
    - **Property 9: HeroLine percentage calculation**
    - **Validates: Requirements 3.2**
    - Use Hypothesis `@given(g=st.integers(0, 100), n=st.integers(1, 200))` where `g <= n`; assert displayed P equals `round(100*g/n, 1)`
  - [ ]* 4.4 Write property-based test: HeroLine appears first
    - **Property 8: HeroLine appears first**
    - **Validates: Requirements 3.1**
    - Use Hypothesis; assert `hero-line` appears at a lower index than `graveyard`, `candles`, `drift-curve`, `exorcise-guide`
  - [ ]* 4.5 Write property-based test: test count display
    - **Property 10: Test count display**
    - **Validates: Requirements 3.3**
    - Use Hypothesis `@given(t=st.integers(0, 500))`; assert output contains `f"{t} tests found"`

- [x] 5. Implement graveyard section and its tests
  - [x] 5.1 Write failing tests for graveyard section
    - Assert one tombstone per ghost entry (presence of each criterion id and truncated/escaped text)
    - Assert feature-group labels appear in alphabetical order using `str.index`
    - Assert the no-ghost message `"No ghosts — all criteria are cited by at least one test."` when list is empty
    - Assert criterion ids within a group appear in lexicographic order
    - Assert HTML injection: criterion text `<b>bold</b>` → output contains `&lt;b&gt;` not `<b>`
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.7_
  - [x] 5.2 Implement the graveyard `<section class="graveyard">` in `render_haunt_report`
    - Group `ghost_entries` by `detail.feature`; sort groups alphabetically; sort within group by `detail.id`
    - Render each tombstone with `html_escape(truncate_text(detail.text))` and `html_escape(detail.id)`
    - Render `html_escape(detail.feature)` as group label
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.7_
  - [ ]* 5.3 Write property-based test: one tombstone per ghost
    - **Property 11: One tombstone per ghost**
    - **Validates: Requirements 4.1**
    - Use Hypothesis; build a list of `GhostEntry` values and assert the output count of `tombstone` class occurrences equals the input length
  - [ ]* 5.4 Write property-based test: alphabetical feature ordering
    - **Property 13: Alphabetical feature ordering**
    - **Validates: Requirements 4.3**
    - Use Hypothesis; generate ghost entries across distinct feature names; assert feature heading positions are sorted
  - [ ]* 5.5 Write property-based test: lexicographic criterion ordering
    - **Property 14: Lexicographic criterion ordering**
    - **Validates: Requirements 4.4**
    - Use Hypothesis; generate multiple criteria for the same feature; assert criterion ids appear in lexicographic order within each group

- [x] 6. Implement candles section and its tests
  - [x] 6.1 Write failing tests for candles section
    - Assert one entry per expired criterion showing id, truncated/escaped text, and `"{gap} days"` label
    - Assert entries ordered by `gap_days` descending
    - Assert the no-expired message `"No expired criteria."` when list is empty
    - _Requirements: 6.1, 6.2, 6.3, 6.4_
  - [x] 6.2 Implement the candles `<section class="candles">` in `render_haunt_report`
    - Sort `expired_entries` by `gap_days` descending; render each with id, escaped+truncated text, and `"{int(gap_days)} days"`
    - _Requirements: 6.1, 6.2, 6.3, 6.4_
  - [ ]* 6.3 Write property-based test: one candle per expired criterion
    - **Property 19: One candle entry per expired criterion**
    - **Validates: Requirements 6.1**
    - Use Hypothesis; assert output entry count equals input list length
  - [ ]* 6.4 Write property-based test: candles sorted by gap descending
    - **Property 21: Candles sorted by gap descending**
    - **Validates: Requirements 6.3**
    - Use Hypothesis; extract gap values from rendered output and assert they are non-increasing
  - [ ]* 6.5 Write property-based test: expiry gap labeled with "days"
    - **Property 20: Expiry gap labeled with "days"**
    - **Validates: Requirements 6.2**
    - Use Hypothesis; assert each expired entry's numeric gap is followed by `" days"` in the output

- [x] 7. Implement inline SVG drift curve and its tests
  - [x] 7.1 Write failing tests for the SVG drift curve
    - Assert output contains `<svg` and `</svg>`
    - Assert output contains two `<polyline` elements
    - Assert ghost polyline uses `stroke="#9e6b4a"` and expired polyline uses `stroke="#e0b04a"`
    - Assert axes (`<line`) and axis label (`<text`) elements are present
    - Assert SVG renders without error for 0 data points, 1 data point, and 10 data points
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_
  - [x] 7.2 Implement the drift curve `<section class="drift-curve">` SVG in `render_haunt_report`
    - Accept `data.drift_data: List[CommitResult]`; compute viewBox from data range
    - Render two `<polyline>` elements; render x-axis, y-axis, and labels; legend circles + text
    - Handle 0 or 1 points: render axes only / single-point marker; no exceptions
    - All label `fill` values must meet WCAG AA against `#1a1d26`
    - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5_
  - [ ]* 7.3 Write property-based test: SVG drift curve with two lines
    - **Property 22: SVG drift curve with two lines**
    - **Validates: Requirements 7.1**
    - Use Hypothesis; generate a list of `CommitResult` values; assert output contains exactly two `<polyline` occurrences
  - [ ]* 7.4 Write property-based test: drift curve color coding
    - **Property 23: Drift curve color coding**
    - **Validates: Requirements 7.2**
    - Use Hypothesis; assert the ghost polyline has `stroke="#9e6b4a"` and expired polyline has `stroke="#e0b04a"`

- [x] 8. Implement exorcise guide section and its tests
  - [x] 8.1 Write failing tests for the exorcise guide
    - Assert the guide box is present after the drift curve section (use `str.index`)
    - Assert the guide text contains `"Validates: Requirements"`, `"Feature:"`, and `"Exorcise"` (or `"exorcise"`)
    - Assert the guide box styling references accent colour `#7c5cbf`
    - _Requirements: 8.1, 8.2, 8.3_
  - [x] 8.2 Implement the exorcise guide `<section class="exorcise-guide">` in `render_haunt_report`
    - Render a visually distinct box with a `border` or `border-left` using `var(--color-accent)` / `#7c5cbf`
    - Include instructions mentioning `Validates: Requirements <criterion_id>`, `Feature: <feature_name>` tags, and the Exorcise hook
    - _Requirements: 8.1, 8.2, 8.3_
  - [ ]* 8.3 Write property-based test: exorcise guide present
    - **Property 25: Exorcise guide present**
    - **Validates: Requirements 8.1**
    - Use Hypothesis; assert `exorcise-guide` appears in the output at an index greater than the drift curve section

- [x] 9. Checkpoint — verify renderer tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 10. Implement the HauntAdapter with criterion text parsing
  - [x] 10.1 Write failing tests for criterion text parsing
    - Create `tests/test_haunt_adapter.py`
    - Build in-memory fixture strings for Format-A (`"1.1 WHEN ..."`) and Format-B (`"1. WHEN ..."` under `### Requirement 3`) criterion lines
    - Assert the parsed `CriterionDetail` has the correct `id`, `feature`, and `text` (marker stripped, full sentence preserved, no truncation)
    - _Requirements: 5.1, 5.2, 5.3_
  - [x] 10.2 Implement `_parse_criterion_line` and `_load_criterion_details` in `revenant/adapters/haunt_data.py`
    - Create `HauntAdapter(repo_root: Path)`
    - `_parse_criterion_line(line, fmt, req_num)` → `(id, text)` using the regex patterns from the design
    - `_load_criterion_details()` → `Dict[str, CriterionDetail]`; walk `self.specs_dir`; skip missing directories gracefully
    - _Requirements: 5.1, 5.2, 5.3, 12.2_
  - [ ]* 10.3 Write property-based test: adapter strips list markers
    - **Property 18: Adapter strips list markers**
    - **Validates: Requirements 5.2**
    - Use Hypothesis; generate arbitrary text with prefixed list markers; assert stored text does not begin with digit + `.` or digit + `.` + digit
  - [ ]* 10.4 Write property-based test: adapter preserves full text
    - **Property 17: Adapter preserves full text**
    - **Validates: Requirements 5.3**
    - Use Hypothesis; generate a long sentence (> 90 chars); parse a synthetic criterion line containing it; assert stored text length equals the original length

- [x] 11. Implement `HauntAdapter.load_haunt_data` and its integration tests
  - [x] 11.1 Write failing integration tests for `load_haunt_data`
    - In `tests/test_haunt_adapter.py`, create a minimal fixture repo in a `tmp_path`: one `requirements.md` with Format-A criteria, a `tests/test_foo.py` file
    - Assert `load_haunt_data()` returns a `HauntData` with correct `total_criteria`, `test_count`, and populated `ghost_entries`
    - _Requirements: 1.1, 5.1_
  - [x] 11.2 Implement `_load_tests` and the `load_haunt_data` body
    - `_load_tests()`: discover `tests/`, `test/`, `__tests__/`, `src/*test*` directories (same logic as `kiro_main`); apply PBT tag expansion from `kiro_citation`
    - `load_haunt_data(commits, loose)`: build `Contract` list, call `audit()`, build ghost/expired entries
    - _Requirements: 1.1, 5.1, 12.2_
  - [x] 11.3 Implement `_compute_drift_curve` using existing git utilities
    - Reuse `list_commits` and `load_snapshot` from `adapters/git_source.py` and the kiro audit pattern from `application/drift.py`
    - Return `List[CommitResult]` in chronological order; fall back gracefully when git history is shorter than `commits`
    - _Requirements: 7.6_
  - [ ]* 11.4 Write integration test for drift curve computation
    - In `tests/test_haunt_adapter.py`, use a fixture git repository initialised with `git init`/`git commit`; call `_compute_drift_curve(3)`; assert 3 (or fewer) `CommitResult` entries returned
    - _Requirements: 7.6_

- [x] 12. Implement CLI `haunt` subcommand and its tests
  - [x] 12.1 Write failing CLI tests
    - Create `tests/test_haunt_cli.py`
    - Test: `haunt_main(["<tmp_fixture_repo>", "--out", str(tmp_path / "out.html")])` returns `0` and the output file exists and contains `<!DOCTYPE html>`
    - Test: missing repo → exit code `2`, error on stderr
    - Test: unwritable output path → exit code `1`, error on stderr
    - Test: `--commits 5` → `drift_data` in output has ≤ 5 points (verify via pattern search in HTML)
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6_
  - [x] 12.2 Implement `haunt_main` in `revenant/cli.py`
    - Add argument parser: positional `repo`, `--out` (required), `--commits` (default 10), `--loose`
    - Validate `repo` is an existing directory; exit 2 with stderr message if not
    - Call `HauntAdapter(repo).load_haunt_data(commits, loose)`, call `render_haunt_report(data)`, write to `out_path`; exit 1 on write failure
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6_
  - [x] 12.3 Update `revenant/__main__.py` to route the `haunt` subcommand
    - Add `elif sys.argv[1] == "haunt": sys.exit(haunt_main(sys.argv[2:]))` branch
    - Import `haunt_main` alongside existing subcommand imports
    - _Requirements: 1.1_
  - [ ]* 12.4 Write property-based test: commits flag controls drift data size
    - **Property 1: Commits flag controls drift data size**
    - **Validates: Requirements 1.3**
    - Use Hypothesis `@given(n=st.integers(1, 20))`; run `haunt_main` on a fixture repo; assert the drift data in the produced HTML references ≤ n commits

- [x] 13. Create Kiro hooks
  - [x] 13.1 Write failing test asserting SaveHook file exists and has correct structure
    - In `tests/test_haunt_cli.py` (or a dedicated test), assert `.kiro/hooks/haunt-save.json` is valid JSON, `trigger` is `"PostFileSave"`, `matcher` matches `".kiro/specs/foo/requirements.md"`, and `command` contains `revenant kiro`
    - _Requirements: 11.1, 11.2_
  - [x] 13.2 Create `.kiro/hooks/haunt-save.json`
    - `PostFileSave` trigger, matcher `\\.kiro/specs/.*/requirements\\.md`, command `python3 -m revenant kiro .`
    - _Requirements: 11.1, 11.2_
  - [x] 13.3 Write failing test asserting ExorciseHook file exists and has correct structure
    - Assert `.kiro/hooks/haunt-exorcise.json` is valid JSON, `trigger` is `"SessionStart"`, action `type` is `"agent"`, prompt contains `kiro . --list` and instructions for tag addition
    - _Requirements: 11.3, 11.4, 11.5_
  - [x] 13.4 Create `.kiro/hooks/haunt-exorcise.json`
    - `SessionStart` trigger, agent action, prompt: enumerate ghosts via `--list`, write tests or add `Validates:` / `Feature:` tags, rerun audit and report before/after counts
    - _Requirements: 11.3, 11.4, 11.5_

- [x] 14. Verify architecture purity
  - [x] 14.1 Confirm `test_purity.py` still passes after all additions
    - Run `pytest tests/test_purity.py`; if the existing purity test does not cover `revenant/application/haunt.py`, add an assertion that `haunt` module's transitive imports include no `os`, `subprocess`, `pathlib`, or network modules
    - _Requirements: 9.1, 9.3, 12.1, 12.4_
  - [ ]* 14.2 Write property-based test: renderer purity
    - **Property 28: Renderer purity**
    - **Validates: Requirements 9.1**
    - Import `revenant.application.haunt`; iterate its `__dict__`; assert no attribute's `__module__` root is `os`, `subprocess`, `pathlib`, `socket`, `urllib`, or `requests`

- [x] 15. Final checkpoint — ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 16. Reword the test-count line to "T test files scanned"
  - Update the renderer and its tests so the line under the HeroLine reads "T test files scanned".
  - _Requirements: 3.3_

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP.
- Every implementation sub-task has a preceding failing test; do not commit code without its test (workspace rule).
- `revenant/domain/` must not gain any new I/O imports; `test_purity.py` enforces this automatically.
- Reuse `CommitResult` from `application/drift.py`, `audit()` from `domain/audit.py`, `list_commits`/`load_snapshot` from `adapters/git_source.py`.
- `html_escape` must replace `&` first to avoid double-escaping.
- Truncation must be applied after escaping (entity characters count toward the 90-character limit only within the renderer's internal representation — apply `truncate_text` on the raw text before escaping, then escape the result to avoid cutting inside an entity).
- SVG points are computed as integer pixel coordinates; no floating-point pixel precision needed.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2"] },
    { "id": 2, "tasks": ["2.1", "10.1"] },
    { "id": 3, "tasks": ["2.2", "10.2"] },
    { "id": 4, "tasks": ["2.3", "2.4", "3.1", "10.3", "10.4"] },
    { "id": 5, "tasks": ["3.2"] },
    { "id": 6, "tasks": ["3.3", "3.4", "3.5", "4.1"] },
    { "id": 7, "tasks": ["4.2"] },
    { "id": 8, "tasks": ["4.3", "4.4", "4.5", "5.1"] },
    { "id": 9, "tasks": ["5.2", "11.1"] },
    { "id": 10, "tasks": ["5.3", "5.4", "5.5", "6.1", "11.2"] },
    { "id": 11, "tasks": ["6.2", "11.3"] },
    { "id": 12, "tasks": ["6.3", "6.4", "6.5", "7.1", "11.4"] },
    { "id": 13, "tasks": ["7.2"] },
    { "id": 14, "tasks": ["7.3", "7.4", "8.1"] },
    { "id": 15, "tasks": ["8.2"] },
    { "id": 16, "tasks": ["8.3", "12.1", "13.1", "13.3"] },
    { "id": 17, "tasks": ["12.2", "13.2", "13.4"] },
    { "id": 18, "tasks": ["12.3"] },
    { "id": 19, "tasks": ["12.4", "14.1"] },
    { "id": 20, "tasks": ["14.2"] }
  ]
}
```

- [x] 15. Keep a long report navigable (Requirement 13, 2026-12-04)
  - [x] 15.1 Red tests first in `tests/test_haunt_navigation.py` (13.1–13.4)
  - [x] 15.2 Collapsed feature groups, jump list, Back to top link, headstone CSS in `revenant/application/haunt.py`
  - _Requirements: 13.1, 13.2, 13.3, 13.4_

- [ ] 16. The report agrees with itself and leads to a run
  - [ ] 16.1 Write failing tests for drift-curve agreement, newest-point labels, "Read all", numeric order, footer, and candle colour
  - [ ] 16.2 Implement per-line blame in the drift curve and the renderer changes
  - _Requirements: 14.1, 14.2, 14.3, 14.4, 14.5, 14.6, 14.7_
