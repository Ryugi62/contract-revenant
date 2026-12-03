"""git 레포에서 커밋 목록과 스냅샷을 읽는 어댑터."""
import subprocess
from pathlib import Path
from typing import List, Tuple

from ..domain.model import Contract, TestFile


class GitError(Exception):
    """git 명령 실행 실패."""


def list_commits(repo: Path, n: int) -> List[Tuple[str, float]]:
    """레포의 최근 n개 커밋을 최신순으로 반환. 각 항목은 (commit_hash, epoch_float)."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "log", "--format=%H %ct", f"-n{n}"],
            capture_output=True, text=True, check=True,
        )
    except subprocess.CalledProcessError as e:
        raise GitError(f"git log failed: {e}") from e

    commits: List[Tuple[str, float]] = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) >= 2:
            commits.append((parts[0], float(parts[1])))
    # git log 는 이미 최신순 출력이지만 명시적으로 정렬
    commits.sort(key=lambda x: x[1], reverse=True)
    return commits


def _git_show(repo: Path, ref: str) -> str:
    """git show <ref> 내용 반환. 오류 시 빈 문자열."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "show", ref],
            capture_output=True, text=True, check=True,
        )
        return result.stdout
    except subprocess.CalledProcessError:
        return ""


def _git_show_tree(repo: Path, commit_hash: str, subdir: str) -> List[str]:
    """git show <hash>:<subdir> 로 하위 파일 목록 반환."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "show", f"{commit_hash}:{subdir}"],
            capture_output=True, text=True, check=True,
        )
        return [line.strip() for line in result.stdout.splitlines() if line.strip()]
    except subprocess.CalledProcessError:
        return []


def _git_file_content(repo: Path, commit_hash: str, path: str) -> str:
    """git show <hash>:<path> 로 파일 내용 반환."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "show", f"{commit_hash}:{path}"],
            capture_output=True, text=True, check=True,
        )
        return result.stdout
    except subprocess.CalledProcessError:
        return ""


def _git_file_mtime(repo: Path, commit_hash: str, path: str) -> float:
    """git log --format=%ct -1 <hash> -- <path> 로 해당 커밋 기준 mtime 반환."""
    try:
        result = subprocess.run(
            ["git", "-C", str(repo), "log", "--format=%ct", "-1", commit_hash, "--", path],
            capture_output=True, text=True, check=True,
        )
        line = result.stdout.strip()
        return float(line) if line else 0.0
    except (subprocess.CalledProcessError, ValueError):
        return 0.0


def load_snapshot(
    repo: Path,
    commit_hash: str,
    spec_subdir: str,
    test_subdir: str,
    loose: bool,
) -> Tuple[List[Contract], List[TestFile]]:
    """특정 커밋 시점의 계약·시험 목록을 반환."""
    # SPEC 파일 열거
    spec_files = [f for f in _git_show_tree(repo, commit_hash, spec_subdir)
                  if f.startswith("SPEC-") and f.endswith(".md")]
    # 시험 파일 열거
    test_files = [f for f in _git_show_tree(repo, commit_hash, test_subdir)
                  if f.startswith("test_") and f.endswith(".py")]

    contracts: List[Contract] = []
    for fname in spec_files:
        path = f"{spec_subdir}/{fname}"
        mtime = _git_file_mtime(repo, commit_hash, path)
        name = fname[:-3]  # .md 제거
        contracts.append(Contract(name=name, changed_at=mtime))

    tests: List[TestFile] = []
    for fname in test_files:
        path = f"{test_subdir}/{fname}"
        content = _git_file_content(repo, commit_hash, path)
        mtime = _git_file_mtime(repo, commit_hash, path)
        tests.append(TestFile(name=fname, text=content, changed_at=mtime))

    return contracts, tests
