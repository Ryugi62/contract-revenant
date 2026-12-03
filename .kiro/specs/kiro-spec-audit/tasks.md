# Tasks — kiro-spec-audit

## Task 1 — Update language steering to English output

- [x] 1.1 Read `.kiro/steering/language.md`.
- [x] 1.2 Replace the user-facing-output rule: change "사용자에게 보이는 출력은 한국어" to "User-facing output is English". Keep the identifier rule (code identifiers in English, 1:1 with SPEC.md terms) and the word-boundary citation rule.
- [x] 1.3 Verify that existing tests still pass after the steering-only change.

## Task 2 — Write failing tests for the kiro_specs adapter

- [x] 2.1 Create `tests/test_kiro_specs_adapter.py`.
  - Test Format-A extraction: flat `1.1 WHEN …` lines produce contracts `feature#1.1`, `feature#1.2`, etc.
  - Test Format-B extraction: `### Requirement 2` heading + numbered list produces `feature#2.1`, `feature#2.2`.
  - Test mixed file: both formats in one file, no double-counting.
  - Test empty specs directory: returns `[]` with no error.
  - Test `changed_at` fallback: when no git repo is detected, `changed_at` equals file `mtime`.
- [x] 2.2 Confirm all new tests fail (adapter not yet written).

## Task 3 — Implement `adapters/kiro_specs.py`

- [x] 3.1 Create `revenant/adapters/kiro_specs.py`.
  - `_parse_format_a(lines: list[str]) -> list[tuple[str, int]]` — returns `(id, 1-based-lineno)` pairs.
  - `_parse_format_b(lines: list[str]) -> list[tuple[str, int]]` — returns `(id, 1-based-lineno)` pairs.
  - `_line_changed_at(repo_root: Path, rel_path: Path, lineno: int, fallback: float) -> float` — runs `git blame --line-porcelain -L lineno,lineno`; returns `fallback` on any error.
  - `load_kiro_contracts(specs_dir: Path, repo: Path | None = None) -> list[Contract]` — walks `specs_dir/*/requirements.md`, calls parsers and `_line_changed_at` per criterion, returns `list[Contract]`.
- [x] 3.2 Run Task-2 tests; iterate until all pass.

## Task 4 — Write failing tests for the PBT-tag citation expander

- [x] 4.1 Create `tests/test_kiro_citation.py`.
  - Test Rule A: file with `Feature: feat` + `Validates: Requirements 1.1` produces synthetic token `feat#1.1` in expanded text.
  - Test Rule A multi-id: `Validates: Requirements 1.1, 1.2` produces both tokens.
  - Test Rule B: explicit `feat#1.1` in text is already citable without expansion (no-op check).
  - Test no false citation: a file with `Feature: feat` + `Validates: Requirements 1.10` does NOT produce token `feat#1.1`.
  - Test unknown feature: `Validates: Requirements 1.1` without matching `Feature:` line produces nothing.
- [x] 4.2 Confirm all new tests fail.

## Task 5 — Implement `application/kiro_citation.py`

- [x] 5.1 Create `revenant/application/kiro_citation.py`.
  - `_parse_pbt_feature(text: str) -> str | None` — extracts feature name from `# Feature: <name>` line (strips leading `#`, optional trailing comma/space and secondary tags like `Property N`).
  - `_parse_pbt_validates(text: str) -> list[str]` — extracts all criterion ids from `# Validates: Requirements x.y, x.z` lines.
  - `expand_pbt_tags(features: list[str], test: TestFile) -> TestFile` — if the test's PBT feature tag matches a known feature, appends `<feature>#<id>` tokens to `text`; returns a new `TestFile` (frozen dataclass).
- [x] 5.2 Verify no `os`, `subprocess`, `pathlib` imports exist in this file (purity rule).
- [x] 5.3 Run Task-4 tests; iterate until all pass.

## Task 6 — Write failing property-based tests

- [x] 6.1 Create `tests/test_kiro_spec_audit_pbt.py` with three `@given` tests:
  ```
  # Feature: kiro-spec-audit, Property 1
  # Validates: Requirements 5.1
  test_ghost_plus_verified_equals_total

  # Feature: kiro-spec-audit, Property 2
  # Validates: Requirements 5.2
  test_expired_lte_verified

  # Feature: kiro-spec-audit, Property 3
  # Validates: Requirements 5.3
  test_word_boundary_no_false_citation
  ```
- [x] 6.2 Confirm tests fail (or error) before implementation is complete.

## Task 7 — Wire the `kiro` CLI sub-command

- [x] 7.1 Add `kiro_main(argv=None) -> int` to `revenant/cli.py`:
  - Argument: `repo` (positional path).
  - Option: `--tests DIR [DIR ...]` (overrides defaults).
  - Option: `--loose` (substring matching).
  - Option: `--list` (print ghost/expired names).
  - Default test roots: `tests`, `test`, `__tests__` subdirs of repo, plus `*test*` files under `repo/src` with `.py .ts .tsx .js` extensions.
  - Load contracts via `load_kiro_contracts`.
  - Load test files (use or extend existing adapter utilities; support `.ts`, `.tsx`, `.js` by reading them as plain text).
  - Expand PBT tags via `expand_pbt_tags`.
  - Call `audit()`.
  - Print `"{G} of {N} acceptance criteria are ghosts ({P:.1f}%)"` as the first line.
- [x] 7.2 Wire `kiro` into `revenant/__main__.py` dispatch (alongside existing `drift-curve`).
- [x] 7.3 Write integration tests in `tests/test_kiro_cli.py`:
  - Smoke test against the repo itself: exit code 0, first line matches `"... of ... acceptance criteria are ghosts ..."`.
  - Bad path → exit code 2.

## Task 8 — Run all property-based tests and ensure purity tests still pass

- [x] 8.1 Run `pytest tests/test_kiro_spec_audit_pbt.py -v`; fix until all three properties pass.
- [x] 8.2 Run `pytest tests/test_purity.py -v`; confirm domain purity is intact.
- [x] 8.3 Run the full test suite `pytest`; confirm no regressions.

## Task 9 — Self-audit smoke test

- [x] 9.1 Run `python3 -m revenant kiro .` from the repo root.
- [x] 9.2 Verify the first output line is `"G of N acceptance criteria are ghosts (P%)"`.
- [x] 9.3 Verify that `kiro-spec-audit#5.1`, `#5.2`, `#5.3` are **not** ghosts (the PBT tests cite them).
- [x] 9.4 Record the self-audit result in a comment in `tests/test_kiro_cli.py`.

## Task 10 — CI gate

- [x] 10. Add the `--max-ghost-pct` CI gate to the `kiro` command
  - [x] 10.1 Write a failing CLI test: ghost% above P exits 1, at or below P exits 0, summary line still printed.
  - [x] 10.2 Implement `--max-ghost-pct` in `kiro_main`.
  - [x] 10.3 Run the full suite.
  - _Requirements: 4.7_
