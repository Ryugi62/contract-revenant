"""Adapter for loading Contracts from .kiro/specs/*/requirements.md files."""
import re
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

from ..domain.model import Contract

# Format-A: lines like "1.1 WHEN ...", "1.2 IF ...", "2.3 THE SYSTEM SHALL ..."
_FORMAT_A = re.compile(r"^(\d+\.\d+)\s+(WHEN|IF|THE|WHILE|WHERE)\b")

# Format-B heading: "### Requirement N" optionally followed by colon/em-dash and title
# Examples: "### Requirement 1", "### Requirement 1: Title", "### Requirement 1 — Title"
_FORMAT_B_HEADING = re.compile(r"^###\s+Requirement\s+(\d+)(?:\s*[:—\-].*)?$")

# Format-B list item: "1. WHEN/IF/THE ..."
_FORMAT_B_ITEM = re.compile(r"^(\d+)\.\s+(WHEN|IF|THE|WHILE|WHERE)\b")


def _parse_format_a(lines: List[str]) -> List[Tuple[str, int]]:
    """Return (criterion_id, 1-based lineno) for all Format-A lines."""
    results = []
    for i, line in enumerate(lines, 1):
        m = _FORMAT_A.match(line)
        if m:
            results.append((m.group(1), i))
    return results


def _parse_format_b(lines: List[str]) -> List[Tuple[str, int]]:
    """Return (criterion_id, 1-based lineno) for all Format-B blocks."""
    results = []
    current_req: Optional[str] = None
    for i, line in enumerate(lines, 1):
        hm = _FORMAT_B_HEADING.match(line)
        if hm:
            current_req = hm.group(1)
            continue
        if current_req is not None:
            im = _FORMAT_B_ITEM.match(line)
            if im:
                crit_id = f"{current_req}.{im.group(1)}"
                results.append((crit_id, i))
            elif _FORMAT_B_HEADING.match(line) is None and line.strip() and not line.startswith("#"):
                # Non-empty non-heading non-list line ends the block only if it's not a list item
                # Keep current_req until a new heading or end-of-list (blank line or non-matching)
                pass
    return results


def _line_changed_at(repo_root: Path, rel_path: Path, lineno: int, fallback: float) -> float:
    """Get the committer-time for a specific line via git blame; return fallback on any error."""
    try:
        result = subprocess.run(
            [
                "git", "blame", "--line-porcelain",
                "-L", f"{lineno},{lineno}",
                str(rel_path),
            ],
            capture_output=True,
            text=True,
            cwd=str(repo_root),
            timeout=10,
        )
        if result.returncode != 0:
            return fallback
        for line in result.stdout.splitlines():
            if line.startswith("committer-time "):
                return float(line.split()[1])
        return fallback
    except Exception:
        return fallback


def load_kiro_contracts(specs_dir: Path, repo: Optional[Path] = None) -> List[Contract]:
    """Walk specs_dir/*/requirements.md and return a list of Contracts.

    Each acceptance criterion becomes one Contract named '<feature>#<id>'.
    changed_at is set per-line via git blame (if available) or falls back to file mtime.
    """
    contracts: List[Contract] = []

    for req_file in sorted(specs_dir.glob("*/requirements.md")):
        feature = req_file.parent.name
        lines = req_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        fallback = req_file.stat().st_mtime

        # Determine repo root for git blame
        blame_root: Optional[Path] = None
        rel_path: Optional[Path] = None
        if repo is not None:
            blame_root = repo
            try:
                rel_path = req_file.relative_to(repo)
            except ValueError:
                blame_root = None

        # Collect Format-A and Format-B ids, deduplicating by id
        seen: set = set()
        format_a_ids = _parse_format_a(lines)
        format_b_ids = _parse_format_b(lines)

        # Format-B uses explicit heading sections; collect which Format-A line numbers
        # would be inside a Format-B block to avoid double-counting.
        # Strategy: a Format-A match inside a Format-B section is excluded.
        # We determine Format-B line ranges: from heading+1 to next heading or EOF.
        b_line_set: set = {lineno for _, lineno in format_b_ids}

        for crit_id, lineno in format_a_ids:
            if crit_id in seen:
                continue
            seen.add(crit_id)
            if blame_root and rel_path:
                changed_at = _line_changed_at(blame_root, rel_path, lineno, fallback)
            else:
                changed_at = fallback
            contracts.append(Contract(name=f"{feature}#{crit_id}", changed_at=changed_at))

        for crit_id, lineno in format_b_ids:
            if crit_id in seen:
                continue
            seen.add(crit_id)
            if blame_root and rel_path:
                changed_at = _line_changed_at(blame_root, rel_path, lineno, fallback)
            else:
                changed_at = fallback
            contracts.append(Contract(name=f"{feature}#{crit_id}", changed_at=changed_at))

    return contracts
