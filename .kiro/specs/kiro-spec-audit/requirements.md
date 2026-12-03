# Requirements — kiro-spec-audit

## Introduction

The `kiro-spec-audit` feature lets any Kiro user audit their own `.kiro/specs/` directory for acceptance-criterion–level coverage. Each acceptance criterion in a `requirements.md` file becomes a Contract named `<feature>#<id>`. A test file cites that contract when it carries a Kiro PBT tag that references the criterion and also mentions the feature name, or when the literal string `<feature>#<id>` appears in the test. The standard `audit()` domain function then classifies every criterion as ghost or verified, and flags verified ones as expired when the criterion line changed after the latest test that cites it.

## Requirements

### Requirement 1 — Acceptance-criterion extraction

1.1 WHEN the adapter reads a `requirements.md` file, THE SYSTEM SHALL extract criterion ids from lines matching the pattern `\d+\.\d+ (WHEN|IF|THE) …` and assign id `<line_number_prefix>` (e.g. `1.1`, `2.3`).

1.2 WHEN the adapter reads a `requirements.md` file that uses the heading format `### Requirement N` followed by a numbered list `1. WHEN/IF/THE …`, THE SYSTEM SHALL assign ids `N.1`, `N.2`, … in list order.

1.3 WHEN both formats appear in the same file, THE SYSTEM SHALL apply each format to the lines where it matches, without double-counting.

1.4 WHEN a criterion is extracted, THE SYSTEM SHALL name the resulting Contract `<feature>#<id>`, where `<feature>` is the name of the directory containing the `requirements.md` file.

1.5 WHEN the `.kiro/specs/` directory contains no `requirements.md` files, THE SYSTEM SHALL return an empty contract list and produce no error.

### Requirement 2 — `changed_at` timestamps

2.1 WHEN the target folder is inside a git repository, THE SYSTEM SHALL obtain `changed_at` for each criterion line by running `git blame --line-porcelain` on the file and reading the `committer-time` field of the responsible commit.

2.2 WHEN the target folder is not inside a git repository (or `git blame` fails), THE SYSTEM SHALL fall back to the file's `mtime` for every criterion in that file.

2.3 WHEN a line has never been committed (new file not yet staged), THE SYSTEM SHALL treat the file's `mtime` as `changed_at` for that line.

2.4 WHEN a test file is tracked by git, THE SYSTEM SHALL use the committer time of the last commit that touched it as its `changed_at` (a fresh clone resets every mtime, which would hide expiry); untracked files fall back to `mtime`.

### Requirement 3 — Citation rule for Kiro PBT tags

3.1 WHEN a test file contains a tag of the form `Validates: Requirements x.y` (or `x.y, x.z, …`) AND also contains `Feature: <feature>`, THE SYSTEM SHALL treat the test as citing `<feature>#x.y` (and `<feature>#x.z`, etc.).

3.2 WHEN a test file contains the literal string `<feature>#x.y` (with word-boundary enforcement unless `--loose`), THE SYSTEM SHALL treat the test as citing `<feature>#x.y`.

3.3 WHEN neither condition in 3.1 nor 3.2 is met, THE SYSTEM SHALL NOT classify the test as citing that criterion.

3.4 THE SYSTEM SHALL implement the PBT-tag citation matching as a pure function in `application/` with no file-system or subprocess imports.

3.5 WHEN tags are written in any comment style (`#`, `//`, ` * `, markdown bold `**Feature: x, Property n**`), THE SYSTEM SHALL recognise them, and each `Validates` tag SHALL bind to the nearest preceding `Feature` tag in the same file.

### Requirement 4 — CLI command

4.1 WHEN the user runs `python3 -m revenant kiro <repo>`, THE SYSTEM SHALL discover contracts from `<repo>/.kiro/specs/*/requirements.md` and test files anywhere under `<repo>`: files named `test_*.py`, `*_test.py`, `*.test.*` or `*.spec.*` (`.py .ts .tsx .js .jsx .mjs .cjs`), plus any such source file inside a `tests/`, `test/`, `__tests__/` or `spec/` folder, skipping `node_modules`, `.git`, `dist`, `build`, virtualenvs and `.kiro`. (Revised 2026-12-03 after auditing public Kiroween repositories: most keep tests colocated or in nested packages.)

4.2 WHEN the user supplies `--tests DIR [DIR ...]`, THE SYSTEM SHALL use those directories instead of the defaults.

4.3 WHEN the first output line is written, THE SYSTEM SHALL format it as: `G of N acceptance criteria are ghosts (P%)`.

4.4 WHEN `--list` is supplied, THE SYSTEM SHALL print the ghost contract names and expired contract names after the summary line.

4.5 WHEN a specified test directory does not exist, THE SYSTEM SHALL print an error to stderr and exit with code 2.

4.6 WHEN `--loose` is supplied, THE SYSTEM SHALL use substring matching instead of word-boundary matching for explicit `<feature>#<id>` citations.

4.7 WHEN `--max-ghost-pct P` is supplied and the ghost percentage is greater than P, THE SYSTEM SHALL exit with code 1 after printing the summary (so CI can fail a pull request that adds untested criteria); otherwise it SHALL exit 0.

### Requirement 5 — Property-based tests

5.1 WHEN property-based tests run for kiro-spec-audit, THE SYSTEM SHALL use `hypothesis` to verify that `ghost_count + verified_count == N` holds for any random set of contracts and test files.

5.2 WHEN property-based tests run for kiro-spec-audit, THE SYSTEM SHALL use `hypothesis` to verify that `expired_count <= verified_count` holds for any random set.

5.3 WHEN property-based tests run for kiro-spec-audit, THE SYSTEM SHALL use `hypothesis` to verify that word-boundary matching does not cite `<feature>#1.1` when only `<feature>#1.10` appears in a test.

5.4 THE SYSTEM SHALL tag every property-based test for this feature with `# Feature: kiro-spec-audit, Property N` and `# Validates: Requirements x.y` so the kiro-spec-audit tool can audit itself.

### Requirement 6 — Purity constraint

6.1 THE SYSTEM SHALL keep all citation-matching logic in `application/` or `domain/`; the adapter in `adapters/kiro_specs.py` may import `pathlib`, `os`, and `subprocess` but MUST NOT import domain logic that itself uses those modules.

6.2 THE SYSTEM SHALL NOT add any `subprocess`, `pathlib`, `os`, or network import to `domain/`.

## Glossary

- **feature**: The directory name of a spec inside `.kiro/specs/`, e.g. `kiro-spec-audit`.
- **criterion id**: A dotted decimal string like `1.1` or `2.3` derived from the requirements format.
- **PBT tag**: A comment in a test file of the form `# Feature: <feature>` and `# Validates: Requirements x.y`.
- Remaining terms (Contract, TestFile, ghost, expired, verified) follow SPEC.md's ubiquitous language.
