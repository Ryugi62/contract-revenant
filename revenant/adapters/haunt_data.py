"""Adapter for loading HauntData from repository filesystem and git history."""
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..application.drift import CommitResult
from ..application.haunt import CriterionDetail, ExpiredEntry, GhostEntry, HauntData
from ..application.kiro_citation import expand_pbt_tags
from ..domain.audit import audit
from ..domain.model import Contract, TestFile
from .kiro_specs import _line_changed_at
from .git_source import GitError, list_commits

# Format-A: "1.1 WHEN/IF/THE ..."
_FORMAT_A = re.compile(r"^(\d+\.\d+)\s+(WHEN|IF|THE)\b")
# Format-B heading: "### Requirement N" optionally followed by colon/em-dash and title
# Examples: "### Requirement 1", "### Requirement 1: Title", "### Requirement 1 — Title"
_FORMAT_B_HEADING = re.compile(r"^###\s+Requirement\s+(\d+)(?:\s*[:—\-].*)?$")
# Format-B item: "1. WHEN/IF/THE ..."
_FORMAT_B_ITEM = re.compile(r"^(\d+)\.\s+(WHEN|IF|THE)\b")


class HauntAdapter:
    """Loads and processes data for the haunted report."""

    def __init__(self, repo_root: Path):
        self.repo = repo_root
        self.specs_dir = repo_root / ".kiro" / "specs"

    def _parse_criterion_line(
        self, line: str, fmt: str, req_num: Optional[str] = None
    ) -> Tuple[str, str]:
        """Extract (criterion_id, text) from a criterion line."""
        if fmt == "A":
            m = _FORMAT_A.match(line)
            if m:
                text = line[m.start(2):].strip()
                return m.group(1), text
        elif fmt == "B":
            m = _FORMAT_B_ITEM.match(line)
            if m and req_num:
                text = line[m.start(2):].strip()
                return f"{req_num}.{m.group(1)}", text
        return "", ""

    def _load_criterion_details(self) -> Dict[str, CriterionDetail]:
        """Parse requirements.md files and extract criterion details."""
        result: Dict[str, CriterionDetail] = {}

        if not self.specs_dir.is_dir():
            return result

        for req_file in sorted(self.specs_dir.glob("*/requirements.md")):
            feature = req_file.parent.name
            try:
                lines = req_file.read_text(encoding="utf-8", errors="ignore").splitlines()
            except Exception:
                continue
            fallback = req_file.stat().st_mtime

            seen: set = set()
            current_req: Optional[str] = None

            for i, line in enumerate(lines, 1):
                # Check Format-B heading
                hm = _FORMAT_B_HEADING.match(line)
                if hm:
                    current_req = hm.group(1)
                    continue

                # Try Format-B item first (if inside a heading block)
                if current_req is not None:
                    im = _FORMAT_B_ITEM.match(line)
                    if im:
                        crit_id, text = self._parse_criterion_line(line, "B", req_num=current_req)
                        full_id = f"{feature}#{crit_id}"
                        if full_id not in seen and crit_id:
                            seen.add(full_id)
                            changed_at = _line_changed_at(self.repo, req_file.relative_to(self.repo), i, fallback)
                            result[full_id] = CriterionDetail(
                                id=full_id,
                                feature=feature,
                                text=text,
                                changed_at=changed_at,
                            )
                        continue

                # Try Format-A
                fa = _FORMAT_A.match(line)
                if fa:
                    crit_id = fa.group(1)
                    full_id = f"{feature}#{crit_id}"
                    if full_id not in seen:
                        seen.add(full_id)
                        _, text = self._parse_criterion_line(line, "A")
                        changed_at = _line_changed_at(self.repo, req_file.relative_to(self.repo), i, fallback)
                        result[full_id] = CriterionDetail(
                            id=full_id,
                            feature=feature,
                            text=text,
                            changed_at=changed_at,
                        )

        return result

    def _load_tests(self) -> List[TestFile]:
        """Auto-discover and load test files."""
        tests: List[TestFile] = []
        test_roots: List[Path] = []

        for name in ["tests", "test", "__tests__"]:
            candidate = self.repo / name
            if candidate.is_dir():
                test_roots.append(candidate)

        src_dir = self.repo / "src"
        if src_dir.is_dir():
            test_roots.append(src_dir)

        for root in test_roots:
            for pattern in ["*.py", "*.ts", "*.tsx", "*.js"]:
                for p in root.rglob(pattern):
                    if root.name == "src" and "test" not in p.name.lower():
                        continue
                    if ".venv" in p.parts or "node_modules" in p.parts:
                        continue
                    try:
                        text = p.read_text(encoding="utf-8", errors="ignore")
                        mtime = p.stat().st_mtime
                        tests.append(TestFile(name=str(p), text=text, changed_at=mtime))
                    except Exception:
                        pass

        # Determine feature names for PBT tag expansion
        criterion_details = self._load_criterion_details()
        features = set()
        for full_id in criterion_details:
            if "#" in full_id:
                features.add(full_id.split("#")[0])

        tests = [expand_pbt_tags(list(features), t) for t in tests]
        return tests

    def _compute_drift_curve(self, commits: int, loose: bool = False) -> List[CommitResult]:
        """Run audit at each of last N commits over kiro specs."""
        try:
            commit_list = list_commits(self.repo, n=commits)
        except (GitError, Exception):
            return []

        if not commit_list:
            return []

        specs_subdir = ".kiro/specs"
        results: List[CommitResult] = []

        for commit_hash, commit_epoch in reversed(commit_list):  # chronological order
            try:
                from .git_source import _git_show_tree, _git_file_content, _git_file_mtime
                # Load requirements files at this commit
                contracts: List[Contract] = []
                try:
                    # List all requirements.md files in .kiro/specs/*/
                    result = subprocess.run(
                        ["git", "-C", str(self.repo), "ls-tree", "-r", "--name-only", commit_hash, specs_subdir + "/"],
                        capture_output=True, text=True, check=True,
                    )
                    req_files = [
                        f for f in result.stdout.splitlines()
                        if f.endswith("requirements.md")
                    ]
                except subprocess.CalledProcessError:
                    req_files = []

                for req_path in req_files:
                    feature = req_path.split("/")[-2]  # .kiro/specs/<feature>/requirements.md
                    content = _git_file_content(self.repo, commit_hash, req_path)
                    file_mtime = _git_file_mtime(self.repo, commit_hash, req_path)
                    lines = content.splitlines()

                    seen: set = set()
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
                                full_id = f"{feature}#{crit_id}"
                                if full_id not in seen:
                                    seen.add(full_id)
                                    contracts.append(Contract(name=full_id, changed_at=file_mtime))
                                continue
                        fa = _FORMAT_A.match(line)
                        if fa:
                            crit_id = fa.group(1)
                            full_id = f"{feature}#{crit_id}"
                            if full_id not in seen:
                                seen.add(full_id)
                                contracts.append(Contract(name=full_id, changed_at=file_mtime))

                # Load tests
                test_files: List[TestFile] = []
                try:
                    t_result = subprocess.run(
                        ["git", "-C", str(self.repo), "ls-tree", "-r", "--name-only", commit_hash, "tests/"],
                        capture_output=True, text=True, check=True,
                    )
                    test_paths = [f for f in t_result.stdout.splitlines() if f.endswith(".py")]
                except subprocess.CalledProcessError:
                    test_paths = []

                features_set = set()
                for c in contracts:
                    if "#" in c.name:
                        features_set.add(c.name.split("#")[0])

                for tp in test_paths:
                    content = _git_file_content(self.repo, commit_hash, tp)
                    mtime = _git_file_mtime(self.repo, commit_hash, tp)
                    test_files.append(TestFile(name=tp, text=content, changed_at=mtime))

                test_files = [expand_pbt_tags(list(features_set), t) for t in test_files]

                rep = audit(contracts, test_files, loose=loose)
                results.append(CommitResult(
                    commit_hash=commit_hash,
                    commit_epoch=commit_epoch,
                    ghost_count=rep.ghost_count,
                    expired_count=rep.expired_count,
                ))
            except Exception:
                # Skip failed commits
                pass

        return results

    def load_haunt_data(self, commits: int = 10, loose: bool = False) -> HauntData:
        """Gather all data needed for the haunted report."""
        criterion_map = self._load_criterion_details()
        tests = self._load_tests()

        contracts = [
            Contract(name=detail.id, changed_at=detail.changed_at)
            for detail in criterion_map.values()
        ]

        audit_rep = audit(contracts, tests, loose=loose)

        ghost_entries = [
            GhostEntry(detail=criterion_map[name])
            for name in audit_rep.ghost_names
            if name in criterion_map
        ]

        expired_entries = [
            ExpiredEntry(detail=criterion_map[name], gap_days=gap)
            for name, gap in zip(audit_rep.expired_names, audit_rep.expired_gaps_days)
            if name in criterion_map
        ]

        drift_data = self._compute_drift_curve(commits, loose)

        return HauntData(
            total_criteria=audit_rep.total,
            ghost_entries=ghost_entries,
            expired_entries=expired_entries,
            test_count=len(tests),
            drift_data=drift_data,
        )
