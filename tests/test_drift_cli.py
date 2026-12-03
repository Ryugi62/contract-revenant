"""drift_curve_main CLI 단위 시험 (git_source monkeypatch)."""
import sys
import io
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from revenant.domain.model import Contract, TestFile
from revenant.adapters.git_source import GitError


# ── 헬퍼 ─────────────────────────────────────────────────────────────────────

def _fake_commits(n=3):
    """n개의 가짜 커밋 반환 (최신순)."""
    return [(f"{'a' * 15}{i:01x}", float(2000 - i * 100)) for i in range(n)]


def _fake_snapshot(contracts=None, tests=None):
    """load_snapshot 반환값 모방."""
    contracts = contracts or [
        Contract("SPEC-foo", 1000.0),
        Contract("SPEC-bar", 1000.0),
    ]
    tests = tests or [
        TestFile("test_foo.py", "# SPEC-foo\n", 2000.0),
    ]
    return contracts, tests


# ── import ────────────────────────────────────────────────────────────────────

from revenant.cli import drift_curve_main


# ── 기본 10 커밋 순회 ──────────────────────────────────────────────────────────

def test_drift_curve_default_10_commits(tmp_path, capsys):
    specs_dir = tmp_path / "specs"
    tests_dir = tmp_path / "tests"
    specs_dir.mkdir(); tests_dir.mkdir()

    commits = _fake_commits(10)

    with patch("revenant.cli.list_commits", return_value=commits) as mock_lc, \
         patch("revenant.cli.load_snapshot", return_value=_fake_snapshot()):
        code = drift_curve_main([str(specs_dir), str(tests_dir)])

    assert code == 0
    mock_lc.assert_called_once()
    # positional 또는 keyword 중 하나에 n=10 이 있으면 통과
    call = mock_lc.call_args
    n_val = call.args[1] if len(call.args) > 1 else call.kwargs.get("n")
    assert n_val == 10


# ── --commits N 옵션 ──────────────────────────────────────────────────────────

def test_drift_curve_commits_option(tmp_path, capsys):
    specs_dir = tmp_path / "specs"
    tests_dir = tmp_path / "tests"
    specs_dir.mkdir(); tests_dir.mkdir()

    commits = _fake_commits(5)

    with patch("revenant.cli.list_commits", return_value=commits) as mock_lc, \
         patch("revenant.cli.load_snapshot", return_value=_fake_snapshot()):
        code = drift_curve_main([str(specs_dir), str(tests_dir), "--commits", "5"])

    assert code == 0
    call = mock_lc.call_args
    n_val = call.args[1] if len(call.args) > 1 else call.kwargs.get("n")
    assert n_val == 5


# ── --out 없을 때 CSV 가 stdout ───────────────────────────────────────────────

def test_drift_curve_csv_to_stdout(tmp_path, capsys):
    specs_dir = tmp_path / "specs"
    tests_dir = tmp_path / "tests"
    specs_dir.mkdir(); tests_dir.mkdir()

    with patch("revenant.cli.list_commits", return_value=_fake_commits(2)), \
         patch("revenant.cli.load_snapshot", return_value=_fake_snapshot()):
        code = drift_curve_main([str(specs_dir), str(tests_dir)])

    assert code == 0
    out = capsys.readouterr().out
    assert "commit_hash,commit_date,ghost_count,expired_count" in out


# ── specs/tests 경로 없을 때 exit 2 ──────────────────────────────────────────

def test_drift_curve_missing_specs_exit_2(tmp_path, capsys):
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    code = drift_curve_main([str(tmp_path / "no_such_specs"), str(tests_dir)])
    assert code == 2


def test_drift_curve_missing_tests_exit_2(tmp_path, capsys):
    specs_dir = tmp_path / "specs"
    specs_dir.mkdir()
    code = drift_curve_main([str(specs_dir), str(tmp_path / "no_such_tests")])
    assert code == 2


# ── GitError 발생 시 exit 1 ───────────────────────────────────────────────────

def test_drift_curve_git_error_exit_1(tmp_path, capsys):
    specs_dir = tmp_path / "specs"
    tests_dir = tmp_path / "tests"
    specs_dir.mkdir(); tests_dir.mkdir()

    with patch("revenant.cli.list_commits", side_effect=GitError("테스트용 오류")):
        code = drift_curve_main([str(specs_dir), str(tests_dir)])

    assert code == 1
    err = capsys.readouterr().err
    assert "GitError" in err or "오류" in err or len(err) > 0


# ── 서브커맨드 라우팅 ──────────────────────────────────────────────────────────

import subprocess as _subprocess


def test_subcommand_drift_curve_routes(tmp_path):
    """python -m revenant drift-curve --help 가 drift-curve 도움말을 출력해야 한다."""
    import sys
    result = _subprocess.run(
        [sys.executable, "-m", "revenant", "drift-curve", "--help"],
        cwd=str(Path(__file__).parent.parent),
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert "drift-curve" in result.stdout or "commits" in result.stdout


def test_subcommand_unknown_routes_to_main_help(tmp_path):
    """python -m revenant --help 가 기존 감사 명령 도움말을 출력해야 한다."""
    import sys
    result = _subprocess.run(
        [sys.executable, "-m", "revenant", "--help"],
        cwd=str(Path(__file__).parent.parent),
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert "specs" in result.stdout
