# Requirements Document

## Introduction

The drift-curve feature replays the contract audit at several commits of a git repository and shows how the number of ghost citations (GhostCitation) and expired contracts (Expired) moves over time — as a CSV file and as one bar per commit in the terminal. It reuses Contract Revenant's existing `audit()` domain logic and keeps all git I/O in the adapters layer.

## Requirements

### 1. Walking commits

1.1 WHEN the user runs `revenant drift-curve specs tests --repo <path>` THE SYSTEM SHALL audit up to N commits (default 10) of that git repository, starting from the newest commit.

1.2 WHEN the `--commits N` option is given THE SYSTEM SHALL audit the N newest commits.

1.3 WHEN the repository has fewer than N commits THE SYSTEM SHALL audit every existing commit and run without an error.

1.4 WHEN reading contract and test files at each commit THE SYSTEM SHALL read file contents with `git show <hash>:<path>` and never check out the working directory.

1.5 WHEN a commit has no contract files or no test files THE SYSTEM SHALL record ghost_count and expired_count as 0 for that commit and continue.

### 2. Reusing the domain audit

2.1 WHEN the file list and contents of a commit are ready THE SYSTEM SHALL call the existing `audit()` function unchanged to get ghost_count and expired_count.

2.2 THE SYSTEM SHALL NOT add git, filesystem, or subprocess code to the domain layer (domain/).

### 3. CSV output

3.1 WHEN the audit finishes THE SYSTEM SHALL produce a CSV with the header `commit_hash,commit_date,ghost_count,expired_count`.

3.2 WHEN the `--out <path>` option is given THE SYSTEM SHALL save the CSV file at that path.

3.3 WHEN the `--out` option is absent THE SYSTEM SHALL write the CSV to standard output.

3.4 WHEN writing the CSV THE SYSTEM SHALL order rows by commit, oldest first (ascending).

3.5 WHEN recording commit_date THE SYSTEM SHALL use ISO 8601 (e.g. `2024-03-15T09:00:00+09:00`).

### 4. Terminal bars

4.1 WHEN the audit finishes THE SYSTEM SHALL print one bar line per commit to the terminal (stderr).

4.2 THE SYSTEM SHALL print each line as `<short_hash> <date> <ghost_bar><expired_bar> G:<ghost_count> E:<expired_count>`.

4.3 THE SYSTEM SHALL draw the ghost bar with `▓` and the expired bar with `░`.

4.4 WHEN computing bar width THE SYSTEM SHALL normalise to the largest ghost_count / expired_count of the run and use at most 20 cells.

4.5 WHEN both ghost_count and expired_count are 0 THE SYSTEM SHALL leave the bar empty and print `G:0 E:0`.

4.6 THE SYSTEM SHALL print a legend (`▓=ghost ░=expired`) as the first line of the terminal bars.

### 5. CLI

5.1 WHEN the user runs `revenant drift-curve specs tests` THE SYSTEM SHALL treat `specs` as the folder with SPEC-*.md files and `tests` as the folder with test_*.py files.

5.2 WHEN the `--repo <path>` option is given THE SYSTEM SHALL use that path as the git repository root.

5.3 WHEN the `--repo` option is absent THE SYSTEM SHALL treat the specs path as the git repository root.

5.4 WHEN the specs or tests path is not an existing directory THE SYSTEM SHALL print an error to stderr and return exit code 2.

5.5 WHEN a git command fails THE SYSTEM SHALL print the error to stderr and return exit code 1.

### 6. Purity

6.1 THE SYSTEM SHALL keep every module in the `domain/` package free of `subprocess`, `pathlib`, `os`, `io`, and git imports (enforced by the existing `test_purity` test).

## Glossary

- **Drift curve (DriftCurve)**: ghost_count and expired_count over a series of commits.
- **Commit snapshot (CommitSnapshot)**: the contract and test files as of one commit hash.
- **Commit result (CommitResult)**: one audit row — commit hash, commit_date, ghost_count, expired_count.
- All other terms (contract, test, ghost citation, expired, …) follow the ubiquitous language of SPEC.md.
