# Design — kiro-spec-audit

## Overview

`kiro-spec-audit` extends Contract Revenant with a new adapter and a new CLI sub-command. It reuses the unchanged `audit()` domain function; only the data-loading path and citation logic are new.

```
.kiro/specs/*/requirements.md
         │  git blame --line-porcelain
         ▼
adapters/kiro_specs.py          → List[Contract]   (name = "<feature>#<id>")
         │
         ├── application/kiro_citation.py          → pure cite() helper
         │        detects PBT tags + explicit form
         ▼
cli.py  `kiro` sub-command
         │  collects TestFile list from default/custom roots
         ▼
domain/audit.py  audit()        → AuditReport  (unchanged)
         │
         ▼
"G of N acceptance criteria are ghosts (P%)"
```

The dependency direction strictly follows the existing Clean Architecture rule:

```
domain ← application ← adapters ← cli
```

---

## Component: `adapters/kiro_specs.py`

**Responsibility**: parse `requirements.md` files and produce `Contract` objects.

### Parsing formats

**Format A** — flat dotted-decimal lines:
```
1.1 WHEN the user … THE SYSTEM SHALL …
2.3 IF the flag … THE SYSTEM SHALL …
```
Regex: `^(\d+\.\d+)\s+(WHEN|IF|THE)\b`

**Format B** — heading + numbered list:
```
### Requirement 3

1. WHEN … THE SYSTEM SHALL …
2. IF  … THE SYSTEM SHALL …
```
Inside a `### Requirement N` section, numbered list items `\d+\.` are assigned ids `N.1`, `N.2`, …

The adapter collects all `(feature, id, line_number)` tuples in a single pass, then queries `changed_at` for each line.

### `changed_at` resolution

```python
def _line_changed_at(repo_root: Path, rel_path: Path, lineno: int, fallback: float) -> float:
    # runs: git blame --line-porcelain -L lineno,lineno -- rel_path
    # parses "committer-time <epoch>" from output
    # returns fallback on any CalledProcessError or non-git directory
```

The adapter detects whether the file is inside a git repo by checking for a `.git` directory at or above the file (using `git rev-parse --show-toplevel`). On failure it falls back to file `mtime` for all lines in that file (one fallback call, not per-line).

### Public API

```python
def load_kiro_contracts(specs_root: Path, repo: Path | None = None) -> list[Contract]:
    """
    Walk specs_root/.kiro/specs/*/requirements.md (or specs_root/*/requirements.md
    if specs_root already points at the specs dir).
    Return one Contract per criterion.
    """
```

---

## Component: `application/kiro_citation.py`

**Responsibility**: decide whether a test file cites a given `<feature>#<id>` criterion.  Pure — no I/O imports.

### Citation rules

```
cite(feature: str, crit_id: str, text: str, loose: bool = False) -> bool
```

Rule A — PBT tag: the test text contains both
  - `Feature: <feature>` (anywhere, case-sensitive)
  - `Validates: Requirements` followed by a comma-separated list that includes `<crit_id>`

Rule B — explicit form: the string `<feature>#<crit_id>` appears in `text` with word-boundary enforcement (or as a plain substring when `loose=True`).

Word boundary for `#`-containing names: a character is a word-boundary neighbour if it is NOT in `[A-Za-z0-9_.-]`. The `#` itself is not alphanumeric so the regex anchor `(?<![\w\-\.])` / `(?![\w\-\.])` applies around the full `<feature>#<id>` token.

### Integration with `audit()`

The existing `audit()` function calls `_cites(contract.name, test.text, loose)` in `domain/audit.py`. That function already handles explicit-form word-boundary matching. The PBT-tag path requires the application layer to pre-process test text: before passing `TestFile` objects to `audit()`, the CLI (or a thin wrapper in `application/`) expands each test's effective citation set.

**Preferred approach**: the `kiro` CLI builds `TestFile` objects whose `text` field has been augmented with explicit `<feature>#<id>` tokens synthesised from the PBT tags present in the file. This keeps `audit()` and `_cites()` completely unchanged.

```python
# application/kiro_citation.py

def expand_pbt_tags(features: list[str], test: TestFile) -> TestFile:
    """
    For every PBT-tag pair found in test.text, append synthetic
    '<feature>#<id>' tokens so that domain/audit._cites() will find them.
    Returns a new TestFile; original is unchanged.
    """
```

---

## Component: CLI `kiro` sub-command (`cli.py`)

```
python3 -m revenant kiro <repo> [--tests DIR ...] [--loose] [--list]
```

Steps:
1. Resolve `<repo>` to an absolute path; check it exists.
2. `load_kiro_contracts(repo / ".kiro" / "specs")` → `contracts`.
3. Collect test roots: defaults are `repo/tests`, `repo/test`, `repo/__tests__`, plus `*test*` files under `repo/src` matching `.py|.ts|.tsx|.js`. Override with `--tests`.
4. For each existing test root, load `TestFile` objects (reuse `load_from_dirs` logic or a lightweight variant that accepts arbitrary file extensions).
5. For each `TestFile`, call `expand_pbt_tags(features, test)` to inject synthetic citation tokens.
6. `audit(contracts, tests, loose=loose)` → `AuditReport`.
7. Print `"{ghost_count} of {total} acceptance criteria are ghosts ({pct:.1f}%)"`.
8. If `--list`: print ghost names and expired names.

Exit codes: 0 = success, 1 = internal error, 2 = bad path argument.

---

## Property-based tests (`tests/test_kiro_spec_audit_pbt.py`)

Each test is tagged with the Kiro PBT convention so kiro-spec-audit can audit itself:

```python
# Feature: kiro-spec-audit, Property 1
# Validates: Requirements 5.1
@given(contracts=..., tests=...)
def test_ghost_plus_verified_equals_total(contracts, tests): ...

# Feature: kiro-spec-audit, Property 2
# Validates: Requirements 5.2
@given(...)
def test_expired_lte_verified(contracts, tests): ...

# Feature: kiro-spec-audit, Property 3
# Validates: Requirements 5.3
@given(...)
def test_word_boundary_no_false_citation(...): ...
```

---

## Data-flow diagram

```
repo/.kiro/specs/
  kiro-spec-audit/requirements.md
  drift-curve/requirements.md
        │
        │  kiro_specs.load_kiro_contracts()
        ▼
  [Contract("kiro-spec-audit#1.1", t1),
   Contract("kiro-spec-audit#1.2", t2), …]

repo/tests/test_kiro_spec_audit_pbt.py
  text = "# Feature: kiro-spec-audit\n# Validates: Requirements 5.1\n…"
        │
        │  expand_pbt_tags(features, test)
        ▼
  TestFile(…, text="…kiro-spec-audit#5.1 …")  ← synthetic token appended

        │
        │  audit(contracts, expanded_tests)
        ▼
  AuditReport(ghost_count=…, verified_count=…, expired_count=…)
        │
        │  cli renders
        ▼
  "3 of 12 acceptance criteria are ghosts (25.0%)"
```

---

## What does NOT change

- `domain/model.py` — no changes.
- `domain/audit.py` — no changes.
- `application/report.py` — no changes (used only by the original `revenant` command).
- `adapters/fs_source.py`, `adapters/git_source.py` — no changes.
- Existing tests — no changes; existing CLI command is preserved.
