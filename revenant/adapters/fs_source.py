"""파일시스템·git에서 계약과 시험을 읽는 어댑터."""
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..domain.model import Contract, TestFile


def git_last_commit_times(repo: Path, subdir: str = ".") -> Dict[str, float]:
    """repo 안 각 파일의 마지막 커밋 epoch초(최신순 git log의 첫 등장). 키는 repo 기준 상대경로."""
    out = subprocess.run(
        ["git", "-C", str(repo), "log", "--name-only", "--format=@%ct", "--", subdir],
        capture_output=True, text=True, check=True).stdout
    times: Dict[str, float] = {}
    cur = 0.0
    for line in out.splitlines():
        if line.startswith("@"):
            cur = float(line[1:])
        elif line.strip():
            times.setdefault(line.strip(), cur)
    return times


def _walk(root: Path, pattern: str, max_depth: Optional[int]):
    for p in sorted(root.rglob(pattern)):
        if max_depth is not None and len(p.relative_to(root).parts) > max_depth:
            continue
        if ".venv" in p.parts or "node_modules" in p.parts:
            continue
        if p.is_file():
            yield p


def load_from_dirs(spec_dir: Path, test_dir: Path, git_repo: Optional[Path] = None,
                   spec_depth: Optional[int] = None) -> Tuple[List[Contract], List[TestFile]]:
    times = git_last_commit_times(git_repo) if git_repo else None

    def when(p: Path) -> float:
        if times is None:
            return p.stat().st_mtime
        return times.get(str(p.resolve().relative_to(git_repo.resolve())), p.stat().st_mtime)

    contracts = [Contract(p.stem, when(p)) for p in _walk(Path(spec_dir), "SPEC-*.md", spec_depth)]
    tests = [TestFile(p.name, p.read_text(errors="ignore"), when(p)) for p in _walk(Path(test_dir), "test_*.py", None)]
    return contracts, tests
