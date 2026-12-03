"""Find test files in real-world layouts and read their last git commit times (I/O lives here)."""
import re
import subprocess
from pathlib import Path
from typing import Dict, List

SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".venv", "venv", "__pycache__",
             ".next", "coverage", ".tox", "site-packages", ".kiro"}
EXTS = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
TEST_DIRS = {"tests", "test", "__tests__", "spec"}
_NAME_RE = re.compile(r"(^test_.*\.py$)|(_test\.py$)|(\.(test|spec)\.[cm]?[jt]sx?$)")


def is_test_path(rel: Path) -> bool:
    if rel.suffix not in EXTS:
        return False
    if _NAME_RE.search(rel.name):
        return True
    return any(part in TEST_DIRS for part in rel.parts[:-1])


def discover_test_files(repo: Path) -> List[Path]:
    out: List[Path] = []
    stack = [repo]
    while stack:
        d = stack.pop()
        try:
            entries = list(d.iterdir())
        except OSError:
            continue
        for p in entries:
            if p.is_dir():
                if p.name not in SKIP_DIRS:
                    stack.append(p)
            elif is_test_path(p.relative_to(repo)):
                out.append(p)
    return sorted(out)


def git_file_times(repo: Path) -> Dict[str, int]:
    """Map repo-relative path -> committer time of the last commit touching it ({} if not git)."""
    try:
        r = subprocess.run(["git", "log", "--format=@%ct", "--name-only"], cwd=repo,
                           capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return {}
    times: Dict[str, int] = {}
    cur = 0
    for line in r.stdout.splitlines():
        if line.startswith("@"):
            cur = int(line[1:])
        elif line and line not in times:
            times[line] = cur
    return times
