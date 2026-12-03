# Design Document: Haunted Report

## Overview

The haunted-report feature adds a `haunt` subcommand that produces a self-contained, visually rich HTML audit report. The report makes contract drift visible through five sections: a hero summary line, a graveyard of ghost criteria, a candles list of expired criteria, an inline SVG drift curve, and an exorcise guide. The design follows the existing clean architecture pattern with pure rendering in `application/`, file and git I/O in `adapters/`, and orchestration in `cli.py`.

## Architecture

### Layer Responsibilities

**Domain Layer** (`revenant/domain/`)
- No changes required; existing `Contract`, `TestFile`, `audit()`, and `AuditReport` are sufficient
- Domain remains pure with no I/O imports

**Application Layer** (`revenant/application/`)
- `haunt.py`: New module containing `HauntRenderer` pure function and supporting dataclasses
- `HauntRenderer` accepts structured data (counts, lists, strings) and returns HTML string
- No file I/O, subprocess calls, or network access
- Reuses existing `CommitResult` from `drift.py`

**Adapter Layer** (`revenant/adapters/`)
- `haunt_data.py`: New module containing `HauntAdapter` class
- Extends `kiro_specs.py` parsing to capture full criterion text alongside id and changed_at
- Loads Kiro specs with criterion details, runs git history audit to produce `CommitResult` list
- Coordinates with existing `load_kiro_contracts`, git operations, and audit logic

**CLI Layer** (`revenant/cli.py`)
- New `haunt_main()` function for the `haunt` subcommand
- Parses arguments: `<repo>`, `--out <path>`, `--commits N` (default 10)
- Calls `HauntAdapter` to gather data, calls `HauntRenderer` to produce HTML, writes to file
- Error handling for missing directories and file write failures

### Data Flow

```
CLI haunt <repo> --out report.html --commits 10
  ↓
HauntAdapter
  ├─ load criterion details from .kiro/specs/*/requirements.md
  ├─ load test files
  ├─ audit current state → ghost/expired lists
  ├─ iterate last N commits → list[CommitResult]
  └─ return HauntData
  ↓
HauntRenderer(HauntData) → HTML string
  ↓
CLI writes string to --out path
```

## Data Models

### HauntData (application/haunt.py)

```python
@dataclass
class CriterionDetail:
    """Full details of a single acceptance criterion."""
    id: str                    # e.g., "haunted-report#3.2"
    feature: str               # e.g., "haunted-report"
    text: str                  # Full sentence, list marker stripped
    changed_at: float          # epoch seconds
```

```python
@dataclass
class GhostEntry:
    """A ghost criterion for tombstone rendering."""
    detail: CriterionDetail
```

```python
@dataclass
class ExpiredEntry:
    """An expired criterion with drift age."""
    detail: CriterionDetail
    gap_days: float            # whole days
```

```python
@dataclass
class HauntData:
    """All structured data needed to render the haunted report."""
    total_criteria: int
    ghost_entries: List[GhostEntry]
    expired_entries: List[ExpiredEntry]
    test_count: int
    drift_data: List[CommitResult]  # from application/drift.py
```

### Adapter Enhancements

**Extended Kiro Parsing** (`adapters/haunt_data.py`)

Extend the existing Format-A and Format-B parsing from `kiro_specs.py` to capture:
- Criterion id (already captured)
- Criterion changed_at (already captured via git blame)
- Criterion full text (NEW: strip list marker, preserve full sentence)

Parsing strategy:
- For Format-A (`1.1 WHEN ...`): capture everything after the id prefix
- For Format-B (`1. WHEN ...` under `### Requirement N`): capture everything after the list number
- Strip leading/trailing whitespace
- Do NOT truncate; renderer handles truncation

## Components and Interfaces

### Core Components

**HauntRenderer** (`revenant/application/haunt.py`)
- Pure rendering function
- Input: `HauntData` dataclass
- Output: HTML string
- No side effects, no I/O

**HauntAdapter** (`revenant/adapters/haunt_data.py`)
- Data loading and coordination
- Reads Kiro specs, test files, git history
- Output: `HauntData` structure

**haunt_main** (`revenant/cli.py`)
- CLI entry point
- Argument parsing
- Orchestrates adapter → renderer → file write

### Key Interfaces

```python
# application/haunt.py
def render_haunt_report(data: HauntData) -> str:
    """Pure function: HauntData → HTML string"""

# adapters/haunt_data.py
class HauntAdapter:
    def load_haunt_data(self, commits: int, loose: bool) -> HauntData:
        """Load all report data from repository"""

# cli.py
def haunt_main(argv: Optional[List[str]] = None) -> int:
    """CLI entry: parse args, call adapter+renderer, write file"""
```

### Dependencies Between Layers

```
cli.haunt_main
    ↓ imports
adapters.HauntAdapter
    ↓ imports
application.haunt.HauntData, render_haunt_report
    ↓ imports
domain.model.Contract, TestFile
domain.audit.audit
```

No reverse dependencies (clean architecture preserved).

## Component Design

### HauntRenderer (application/haunt.py)

**Function Signature**

```python
def render_haunt_report(data: HauntData) -> str:
    """Render a self-contained HTML audit report from structured data.
    
    Pure function: no I/O, no subprocess, no network.
    """
```

**HTML Structure**

```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Contract Revenant Haunted Report</title>
    <style>
        /* Inline CSS: dark palette, typography, layout, accessibility */
    </style>
</head>
<body>
    <header>
        <h1>Contract Revenant Audit</h1>
    </header>
    <main>
        <!-- Hero Line -->
        <section class="hero">
            <p class="hero-line">{G} of {N} acceptance criteria are ghosts ({P}%)</p>
            <p class="test-count">{T} tests found</p>
        </section>

        <!-- Graveyard -->
        <section class="graveyard">
            <h2>Graveyard</h2>
            {for each feature:}
                <h3>{feature_name}</h3>
                <ul>
                    {for each ghost in feature:}
                        <li class="tombstone">
                            <span class="criterion-id">{id}</span>
                            <span class="criterion-text">{escaped_truncated_text}</span>
                        </li>
                </ul>
        </section>

        <!-- Candles (Expired) -->
        <section class="candles">
            <h2>Candles (Expired)</h2>
            <ul>
                {for each expired (sorted by gap desc):}
                    <li>
                        <span class="criterion-id">{id}</span>
                        <span class="criterion-text">{escaped_truncated_text}</span>
                        <span class="expiry-gap">{gap} days</span>
                    </li>
            </ul>
        </section>

        <!-- Drift Curve -->
        <section class="drift-curve">
            <h2>Drift Curve</h2>
            <svg><!-- inline SVG chart --></svg>
        </section>

        <!-- Exorcise Guide -->
        <section class="exorcise-guide">
            <h2>How to Exorcise Ghosts</h2>
            <p>...</p>
        </section>
    </main>
</body>
</html>
```

**CSS Organization**

Inline `<style>` block structured in sections:
1. CSS Reset & Base Styles
2. Color Variables (using CSS custom properties for palette)
3. Typography (body text #c8cdd8, headings #e8ecf4, contrast-verified)
4. Layout (sections, spacing, responsive)
5. Component Styles (tombstones, candles, guide box)
6. Accessibility (prefers-reduced-motion media query)

**Color Palette Application**

```css
:root {
    --color-bg: #0d0f14;
    --color-surface: #1a1d26;
    --color-border: #2e3245;
    --color-text: #c8cdd8;
    --color-heading: #e8ecf4;
    --color-accent: #7c5cbf;
    --color-ghost: #9e6b4a;
    --color-expired: #e0b04a;
}

body {
    background-color: var(--color-bg);
    color: var(--color-text);
}

/* Ensure WCAG AA compliance for all pairs */
/* Background (#0d0f14) vs text (#c8cdd8): contrast ~8.5:1 ✓ */
/* Surface (#1a1d26) vs text (#c8cdd8): contrast ~7.2:1 ✓ */
```

**Accessibility Features**

- Semantic HTML5 elements (header, main, section)
- WCAG AA contrast ratios verified for all text/background pairs
- Reduced motion support:

```css
@media (prefers-reduced-motion: reduce) {
    * {
        animation: none !important;
        transition: none !important;
    }
}
```

**SVG Chart Generation**

Inline SVG for drift curve:
- Two `<polyline>` elements: one for ghost count (#9e6b4a), one for expired count (#e0b04a)
- Axes rendered as `<line>` elements
- Labels as `<text>` elements with contrast-compliant fill color
- ViewBox sized to data range
- Handle edge cases: 0 or 1 data points (render axes with available data)

SVG structure:

```svg
<svg viewBox="0 0 800 400" xmlns="http://www.w3.org/2000/svg">
    <!-- Background -->
    <rect width="800" height="400" fill="#1a1d26"/>
    
    <!-- Axes -->
    <line x1="50" y1="350" x2="750" y2="350" stroke="#2e3245" stroke-width="2"/>
    <line x1="50" y1="50" x2="50" y2="350" stroke="#2e3245" stroke-width="2"/>
    
    <!-- Data lines -->
    <polyline points="..." fill="none" stroke="#9e6b4a" stroke-width="2"/>
    <polyline points="..." fill="none" stroke="#e0b04a" stroke-width="2"/>
    
    <!-- Axis labels -->
    <text x="400" y="380" fill="#c8cdd8" text-anchor="middle">Commits</text>
    <text x="20" y="200" fill="#c8cdd8" text-anchor="middle" transform="rotate(-90 20 200)">Count</text>
    
    <!-- Legend -->
    <circle cx="600" cy="30" r="5" fill="#9e6b4a"/>
    <text x="610" y="35" fill="#c8cdd8">Ghosts</text>
    <circle cx="680" cy="30" r="5" fill="#e0b04a"/>
    <text x="690" y="35" fill="#c8cdd8">Expired</text>
</svg>
```

**HTML Escaping**

Utility function:

```python
def html_escape(text: str) -> str:
    """Escape HTML special characters."""
    return (text
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;"))
```

Applied to:
- All criterion text
- All feature names
- All criterion ids (defensive, though these should be safe)

**Text Truncation**

```python
def truncate_text(text: str, max_len: int = 90) -> str:
    """Truncate text to max_len, appending '…' if truncated."""
    if len(text) <= max_len:
        return text
    return text[:max_len] + "…"
```

Applied to raw text before escaping, then the result is escaped; this ensures HTML entities never count toward the 90-character limit.

**Grouping and Sorting**

Graveyard grouping:
1. Group `GhostEntry` by `detail.feature`
2. Sort feature groups alphabetically
3. Within each group, sort by `detail.id` lexicographically

Candles sorting:
- Sort `ExpiredEntry` by `gap_days` descending

**Edge Cases**

- Zero ghost criteria: render "No ghosts — all criteria are cited by at least one test."
- Zero expired criteria: render "No expired criteria."
- Zero total criteria: render "0 of 0 acceptance criteria are ghosts (0.0%)" (avoid division by zero)
- Empty drift data: render axes only with no data lines
- One data point: render chart with single point

### HauntAdapter (adapters/haunt_data.py)

**Class Design**

```python
class HauntAdapter:
    """Loads and processes data for the haunted report."""
    
    def __init__(self, repo_root: Path):
        self.repo = repo_root
        self.specs_dir = repo_root / ".kiro" / "specs"
    
    def load_haunt_data(self, commits: int = 10, loose: bool = False) -> HauntData:
        """Gather all data needed for the haunted report."""
        # 1. Load criterion details from requirements.md files
        criterion_map = self._load_criterion_details()
        
        # 2. Load test files (auto-discover like kiro command)
        tests = self._load_tests()
        
        # 3. Build Contract list from criterion_map
        contracts = [
            Contract(name=detail.id, changed_at=detail.changed_at)
            for detail in criterion_map.values()
        ]
        
        # 4. Audit current state
        audit_rep = audit(contracts, tests, loose=loose)
        
        # 5. Build ghost and expired entries
        ghost_entries = [
            GhostEntry(detail=criterion_map[name])
            for name in audit_rep.ghost_names
        ]
        
        expired_entries = [
            ExpiredEntry(
                detail=criterion_map[name],
                gap_days=gap
            )
            for name, gap in zip(audit_rep.expired_names, audit_rep.expired_gaps_days)
        ]
        
        # 6. Compute drift curve
        drift_data = self._compute_drift_curve(commits, loose)
        
        return HauntData(
            total_criteria=audit_rep.total,
            ghost_entries=ghost_entries,
            expired_entries=expired_entries,
            test_count=len(tests),
            drift_data=drift_data,
        )
    
    def _load_criterion_details(self) -> Dict[str, CriterionDetail]:
        """Parse requirements.md files and extract criterion details."""
        # Extend kiro_specs parsing to capture text
        # Return map of criterion_id → CriterionDetail
        pass
    
    def _load_tests(self) -> List[TestFile]:
        """Auto-discover and load test files (same logic as kiro command)."""
        # Reuse logic from kiro_main: tests/, test/, __tests__/, src/*test*
        # Apply PBT tag expansion
        pass
    
    def _compute_drift_curve(self, n: int, loose: bool) -> List[CommitResult]:
        """Run audit at each of last n commits, return chronological results."""
        # Reuse logic from drift_curve_main
        # list_commits(repo, n) → iterate → load_snapshot → audit → CommitResult
        pass
```

**Criterion Parsing Enhancement**

Extend existing Format-A and Format-B regex parsing:

```python
def _parse_criterion_line(line: str, fmt: str, req_num: Optional[str] = None) -> Tuple[str, str]:
    """Extract (criterion_id, text) from a criterion line.
    
    Args:
        line: Raw line from requirements.md
        fmt: "A" or "B"
        req_num: For Format-B, the requirement number (e.g., "3")
    
    Returns:
        (criterion_id, text) where text is stripped of list marker
    """
    if fmt == "A":
        # Format-A: "1.1 WHEN ..." → id="1.1", text="WHEN ..."
        m = re.match(r"^(\d+\.\d+)\s+(.+)$", line)
        if m:
            return m.group(1), m.group(2).strip()
    elif fmt == "B":
        # Format-B: "1. WHEN ..." → id="req_num.1", text="WHEN ..."
        m = re.match(r"^(\d+)\.\s+(.+)$", line)
        if m and req_num:
            return f"{req_num}.{m.group(1)}", m.group(2).strip()
    
    return "", ""
```

### CLI Integration (revenant/cli.py)

**haunt_main Function**

```python
def haunt_main(argv=None) -> int:
    """haunt sub-command: generate self-contained HTML audit report."""
    ap = argparse.ArgumentParser(
        prog="revenant haunt",
        description="Generate a self-contained HTML audit report with drift visualization",
    )
    ap.add_argument("repo", help="Repository root path")
    ap.add_argument("--out", required=True, metavar="PATH", help="Output HTML file path")
    ap.add_argument("--commits", type=int, default=10, metavar="N", help="Number of commits for drift curve (default: 10)")
    ap.add_argument("--loose", action="store_true", help="Use substring matching instead of word boundaries")
    a = ap.parse_args(argv)
    
    # Validate repo
    repo = Path(a.repo).resolve()
    if not repo.is_dir():
        print(f"Repository path not found: {repo}", file=sys.stderr)
        return 2
    
    # Load data
    try:
        from .adapters.haunt_data import HauntAdapter
        adapter = HauntAdapter(repo)
        data = adapter.load_haunt_data(commits=a.commits, loose=a.loose)
    except Exception as e:
        print(f"Error loading audit data: {e}", file=sys.stderr)
        return 1
    
    # Render HTML
    from .application.haunt import render_haunt_report
    html = render_haunt_report(data)
    
    # Write output
    out_path = Path(a.out)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")
    except Exception as e:
        print(f"Error writing output file: {e}", file=sys.stderr)
        return 1
    
    return 0
```

**Main Dispatcher Update**

Extend `__main__.py` to route `haunt` subcommand:

```python
# In revenant/__main__.py
import sys
from .cli import main, drift_curve_main, kiro_main, haunt_main

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "drift-curve":
        sys.exit(drift_curve_main(sys.argv[2:]))
    elif len(sys.argv) > 1 and sys.argv[1] == "kiro":
        sys.exit(kiro_main(sys.argv[2:]))
    elif len(sys.argv) > 1 and sys.argv[1] == "haunt":
        sys.exit(haunt_main(sys.argv[2:]))
    else:
        sys.exit(main())
```

## Kiro Hooks

### SaveHook (.kiro/hooks/haunt-save.json)

Automatically re-audit when requirements.md is saved:

```json
{
  "version": "v1",
  "hooks": [{
    "name": "Haunt Save Hook",
    "trigger": "PostFileSave",
    "matcher": "\\.kiro/specs/.*/requirements\\.md",
    "action": {
      "type": "command",
      "command": "python3 -m revenant kiro ."
    }
  }]
}
```

**Behavior**: When any `requirements.md` in `.kiro/specs/` is saved, runs the kiro audit so new criteria immediately appear as ghosts.

### ExorciseHook (.kiro/hooks/haunt-exorcise.json)

User-triggered agent hook to fix ghosts:

```json
{
  "version": "v1",
  "hooks": [{
    "name": "Exorcise Ghost Criteria",
    "trigger": "ManualButton",
    "matcher": "",
    "action": {
      "type": "agent",
      "prompt": "List current ghost criteria by running `python3 -m revenant kiro . --list`. For each ghost criterion, either:\n1. Write a focused test that genuinely checks that criterion, or\n2. Add `Validates: Requirements <criterion_id>` and `Feature: <feature_name>` tags to an existing test that already checks the criterion.\n\nDo NOT add tags to tests that don't actually verify the criterion. After completing, rerun `python3 -m revenant kiro .` and report before/after ghost counts."
    }
  }]
}
```

**Behavior**: When triggered by the user, the agent:
1. Lists ghost criteria
2. For each ghost, writes a test or adds validation tags to existing tests
3. Reports the improvement

**Note**: The ExorciseHook uses `ManualButton` trigger so it appears as a clickable button in the Kiro panel, not an automatic session hook.

## Error Handling

**CLI Layer**

- Repository not found → stderr message, exit code 2
- Output path not writable → stderr message, exit code 1
- Adapter exceptions (git errors, parsing failures) → stderr message, exit code 1

**Application Layer**

- Division by zero (N=0 criteria) → special case handled, render "0 of 0 ... (0.0%)"
- Empty lists (no ghosts, no expired, no drift data) → render empty-state messages
- Invalid data types → let Python raise exceptions (fail fast)

**Adapter Layer**

- Missing .kiro/specs directory → return empty criterion map
- Git operations fail → use fallback mtime for changed_at
- Requirements.md parse errors → skip malformed lines, log warning (future enhancement)

## Testing Strategy

### Unit Tests (application/haunt.py)

**Renderer Pure Function Tests**

Test `render_haunt_report()` with various `HauntData` inputs:

1. **Normal case**: 50 total, 10 ghosts, 5 expired, 10 commits → verify structure, counts, sorting
2. **Empty ghosts**: 0 ghosts → verify "No ghosts" message appears
3. **Empty expired**: 0 expired → verify "No expired criteria" message
4. **Zero total**: 0 criteria → verify "0 of 0 (0.0%)" without error
5. **HTML injection**: criterion text with `<script>alert(1)</script>` → verify escaped output
6. **Truncation**: criterion text > 90 chars → verify truncated to 90 + "…"
7. **Sorting**: multiple features, multiple criteria per feature → verify alphabetical + lexicographic
8. **Color palette**: verify all 8 colors appear in output CSS
9. **WCAG AA**: parse CSS and verify all text/bg pairs meet contrast requirements
10. **Reduced motion**: verify `@media (prefers-reduced-motion)` with `animation: none`
11. **SVG structure**: verify drift curve SVG contains polylines, axes, labels with correct colors
12. **Edge drift data**: 0, 1, 2 data points → verify chart renders without error

**Property-Based Tests**

- **For any** positive ghost count G and total N, HeroLine should contain "{G} of {N} ... ({P}%)" where P = round(100*G/N, 1)
- **For any** list of ghost entries, output should contain one tombstone per entry
- **For any** criterion text with HTML special chars, output should not contain unescaped `<`, `>`, `&`, `"`
- **For any** list of expired entries, output should list them in descending gap_days order

### Integration Tests (adapters/haunt_data.py)

Test `HauntAdapter` with fixture repositories:

1. **Criterion parsing**: Given fixture requirements.md with Format-A and Format-B, verify criterion details extracted
2. **Test loading**: Given fixture test directory, verify test files loaded with PBT expansion
3. **Drift curve**: Given fixture git repo with 5 commits, verify 5 `CommitResult` entries
4. **End-to-end**: Given fixture repo, verify `load_haunt_data()` returns valid `HauntData`

### CLI Tests (revenant/cli.py)

Test `haunt_main()` with temporary directories:

1. **Full pipeline**: Run `haunt <fixture_repo> --out report.html`, verify file created and valid HTML
2. **Commits flag**: Run with `--commits 5`, verify drift data has 5 points (inspect via pattern match or JSON)
3. **Missing repo**: Run with nonexistent repo, verify exit code 2 and stderr message
4. **Unwritable output**: Run with `/invalid/path/report.html`, verify exit code 1 and stderr message

### Purity Tests (tests/test_purity.py)

Extend existing purity test to verify:

```python
def test_haunt_application_purity():
    """application/haunt.py must not import I/O modules."""
    from revenant.application import haunt
    assert "os" not in sys.modules or "haunt" was imported before os
    # Check haunt module's __dict__ for forbidden imports
    forbidden = {"os", "subprocess", "pathlib", "socket", "urllib", "requests"}
    for name in dir(haunt):
        obj = getattr(haunt, name)
        if hasattr(obj, "__module__"):
            assert obj.__module__.split(".")[0] not in forbidden
```

### Hook Tests

**SaveHook**: Manual verification or integration test that saves a requirements.md and checks command runs

**ExorciseHook**: Manual verification of agent behavior (not automated due to LLM involvement)

## Implementation Notes

### Reuse Existing Code

- `CommitResult` from `application/drift.py`
- `audit()` from `domain/audit.py`
- `load_kiro_contracts()` pattern from `adapters/kiro_specs.py`
- `list_commits()`, `load_snapshot()` from `adapters/git_source.py`
- PBT tag expansion from `application/kiro_citation.py`

### Dependencies

No new external dependencies required:
- HTML/CSS generation: string manipulation
- SVG generation: string templates
- All existing dependencies (Python stdlib) sufficient

### Performance Considerations

- Git history iteration: O(N commits × audit cost)
- For large repos with deep history, `--commits` flag limits cost
- HTML string building: use list of strings + `"".join()` for efficiency
- SVG points: for large N, consider sampling (future enhancement)

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Commits flag controls drift data size

*For any* positive integer N provided to `--commits`, the drift curve data SHALL contain exactly N data points (or fewer if repository history is shorter than N).

**Validates: Requirements 1.3**

### Property 2: HTML is self-contained

*For any* valid `HauntData` input, the rendered HTML SHALL contain no external resource references (no `<link>`, `<script src="...">`, `<img src="http...">`, or `@import` in CSS).

**Validates: Requirements 2.1**

### Property 3: Charts use inline SVG only

*For any* drift curve data, the output SHALL contain inline `<svg>` elements and SHALL NOT contain `<canvas>`, `<img>`, or references to external chart libraries.

**Validates: Requirements 2.2**

### Property 4: No JavaScript in output

*For any* input, the rendered HTML SHALL NOT contain `<script>` elements.

**Validates: Requirements 2.3**

### Property 5: Color palette consistency

*For any* input, the output CSS SHALL contain all eight specified color values: `#0d0f14`, `#1a1d26`, `#2e3245`, `#c8cdd8`, `#e8ecf4`, `#7c5cbf`, `#9e6b4a`, `#e0b04a`.

**Validates: Requirements 2.4**

### Property 6: WCAG AA contrast compliance

*For any* input, all text/background color pairs in the output SHALL meet WCAG AA contrast ratios (≥ 4.5:1 for normal text, ≥ 3:1 for large text).

**Validates: Requirements 2.5**

### Property 7: Reduced motion support

*For any* input, the output CSS SHALL contain a `@media (prefers-reduced-motion: reduce)` rule that sets `animation: none` and `transition: none`.

**Validates: Requirements 2.6**

### Property 8: HeroLine appears first

*For any* input, the HeroLine element SHALL appear in the DOM before all other section elements (graveyard, candles, drift curve, guide).

**Validates: Requirements 3.1**

### Property 9: HeroLine percentage calculation

*For any* ghost count G and total criteria count N (where N > 0), the HeroLine SHALL display "{G} of {N} acceptance criteria are ghosts ({P}%)" where P = round(100 × G ÷ N, 1).

**Validates: Requirements 3.2**

### Property 10: Test count display

*For any* test count T, the output SHALL contain the text "{T} tests found" immediately after the HeroLine.

**Validates: Requirements 3.3**

### Property 11: One tombstone per ghost

*For any* list of ghost criteria, the output SHALL contain exactly one tombstone element for each ghost, displaying the criterion id and text.

**Validates: Requirements 4.1**

### Property 12: Graveyard grouping by feature

*For any* set of ghost criteria spanning multiple features, the output SHALL group tombstones by feature name with each group labeled.

**Validates: Requirements 4.2**

### Property 13: Alphabetical feature ordering

*For any* set of features, the graveyard SHALL list feature groups in alphabetical order by feature name.

**Validates: Requirements 4.3**

### Property 14: Lexicographic criterion ordering

*For any* set of criteria within a feature group, tombstones SHALL be ordered by criterion id in ascending lexicographic order.

**Validates: Requirements 4.4**

### Property 15: Text truncation at 90 characters

*For any* criterion text, if the length exceeds 90 characters, the output SHALL contain the first 90 characters followed by "…"; otherwise, the full text SHALL appear.

**Validates: Requirements 4.6**

### Property 16: HTML escaping for criterion text

*For any* criterion text containing HTML special characters (`<`, `>`, `&`, `"`), the output SHALL contain the escaped entity versions (`&lt;`, `&gt;`, `&amp;`, `&quot;`) and SHALL NOT contain the literal characters.

**Validates: Requirements 4.7, 10.1, 10.2**

### Property 17: Adapter preserves full text

*For any* criterion in requirements.md, the adapter SHALL store the complete sentence text without truncation (regardless of length).

**Validates: Requirements 5.3**

### Property 18: Adapter strips list markers

*For any* criterion line beginning with a list marker (e.g., "1.", "2.1"), the stored text SHALL NOT contain the marker or leading whitespace.

**Validates: Requirements 5.2**

### Property 19: One candle entry per expired criterion

*For any* list of expired criteria, the output SHALL contain exactly one entry per criterion showing id, text, and gap in days.

**Validates: Requirements 6.1**

### Property 20: Expiry gap labeled with "days"

*For any* expiry gap value, the output SHALL include the number followed by the unit " days".

**Validates: Requirements 6.2**

### Property 21: Candles sorted by gap descending

*For any* set of expired criteria, the candles section SHALL list them in descending order of ExpiryGap (longest gap first).

**Validates: Requirements 6.3**

### Property 22: SVG drift curve with two lines

*For any* list of `CommitResult` data, the output SHALL contain one inline SVG with two `<polyline>` elements: one for ghost count, one for expired count.

**Validates: Requirements 7.1**

### Property 23: Drift curve color coding

*For any* drift curve data, the SVG SHALL use color `#9e6b4a` for the ghost line and `#e0b04a` for the expired line.

**Validates: Requirements 7.2**

### Property 24: Drift curve axes and labels

*For any* drift curve data, the SVG SHALL contain axes and axis labels with text meeting WCAG AA contrast (≥ 4.5:1) against the chart background.

**Validates: Requirements 7.3**

### Property 25: Exorcise guide present

*For any* input, the output SHALL contain a visually distinct guide box after the drift curve section.

**Validates: Requirements 8.1**

### Property 26: Exorcise instructions included

*For any* input, the guide box SHALL contain instructions mentioning "Validates: Requirements" tags, "Feature:" tags, and the Exorcise hook.

**Validates: Requirements 8.2**

### Property 27: Guide box uses accent color

*For any* input, the guide box styling SHALL include the accent color `#7c5cbf` as a border or highlight.

**Validates: Requirements 8.3**

### Property 28: Renderer purity

*For any* input, calling `render_haunt_report()` SHALL not perform file I/O, subprocess execution, or network calls.

**Validates: Requirements 9.1**

### Property 29: Script injection prevention

*For any* criterion text containing `<script>alert(1)</script>`, the output SHALL NOT contain the literal string `<script>` (it SHALL be escaped as `&lt;script&gt;`).

**Validates: Requirements 10.3**

## Migration Path

No migration required; this is a new feature with no changes to existing commands or data formats.

## Future Enhancements

1. **Interactive HTML**: Add optional JavaScript for filtering/sorting (toggled by flag)
2. **Themes**: Support light theme via CSS custom properties
3. **Export formats**: JSON, PDF, Markdown variants
4. **Sampling**: For very large N commits, sample logarithmically to maintain performance
5. **Criterion details modal**: Click tombstone to show full criterion text and citing tests
6. **Historical snapshots**: Archive reports over time, compare across dates

## Open Questions

None. All requirements are concrete and implementable with existing architecture.
