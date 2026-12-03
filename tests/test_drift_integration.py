"""drift-curve 통합 시험: tmpdir 에 실제 git 레포를 초기화하고 여러 커밋을 만든다."""
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from revenant.cli import drift_curve_main


def _git(repo: Path, *args, check=True):
    return subprocess.run(
        ["git", "-C", str(repo)] + list(args),
        capture_output=True, text=True, check=check,
    )


def _setup_repo(tmp_path: Path) -> Path:
    """3개 커밋을 가진 git 레포를 만들어 반환한다."""
    repo = tmp_path / "repo"
    repo.mkdir()
    specs = repo / "specs"
    tests = repo / "tests"
    specs.mkdir()
    tests.mkdir()

    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")

    # 커밋 1: SPEC-foo 만 있고 시험 없음 → ghost=1
    (specs / "SPEC-foo.md").write_text("# foo 계약\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "커밋1: SPEC-foo 추가", "--allow-empty")

    # 커밋 2: test_foo.py 추가 → ghost=0, expired=0 (시험이 더 최근)
    (tests / "test_foo.py").write_text("# SPEC-foo\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "커밋2: test_foo 추가")

    # 커밋 3: SPEC-foo 를 갱신 → expired=1
    (specs / "SPEC-foo.md").write_text("# foo 계약 v2\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "커밋3: SPEC-foo 갱신")

    return repo


def test_integration_csv_row_count(tmp_path, capsys):
    repo = _setup_repo(tmp_path)
    code = drift_curve_main([
        "specs", "tests",
        "--repo", str(repo),
        "--commits", "3",
    ])
    assert code == 0
    out = capsys.readouterr().out
    lines = [l for l in out.splitlines() if l.strip()]
    # 헤더 1줄 + 데이터 3줄
    assert len(lines) == 4, f"CSV 줄 수 불일치: {lines}"


def test_integration_csv_has_header(tmp_path, capsys):
    repo = _setup_repo(tmp_path)
    drift_curve_main(["specs", "tests", "--repo", str(repo), "--commits", "3"])
    out = capsys.readouterr().out
    assert out.splitlines()[0] == "commit_hash,commit_date,ghost_count,expired_count"


def test_integration_ghost_and_expired_values(tmp_path, capsys):
    """ghost_count와 expired_count 가 0 이상 정수인지 확인."""
    repo = _setup_repo(tmp_path)
    drift_curve_main(["specs", "tests", "--repo", str(repo), "--commits", "3"])
    out = capsys.readouterr().out
    data_lines = out.splitlines()[1:]
    for line in data_lines:
        parts = line.split(",")
        assert len(parts) == 4
        ghost = int(parts[2])
        expired = int(parts[3])
        assert ghost >= 0
        assert expired >= 0


def test_integration_bar_on_stderr(tmp_path, capsys):
    """막대 차트가 stderr 로 나오는지 확인."""
    repo = _setup_repo(tmp_path)
    drift_curve_main(["specs", "tests", "--repo", str(repo), "--commits", "3"])
    err = capsys.readouterr().err
    assert "▓" in err or "░" in err or "유령인용" in err


def test_integration_out_file(tmp_path, capsys):
    """--out 옵션으로 CSV 파일이 저장되는지 확인."""
    repo = _setup_repo(tmp_path)
    out_file = tmp_path / "result.csv"
    code = drift_curve_main([
        "specs", "tests",
        "--repo", str(repo),
        "--commits", "3",
        "--out", str(out_file),
    ])
    assert code == 0
    assert out_file.exists()
    content = out_file.read_text()
    assert "commit_hash" in content
