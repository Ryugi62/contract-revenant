"""git_source 어댑터 단위 시험 (subprocess monkeypatch)."""
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
import subprocess

from revenant.adapters.git_source import list_commits, load_snapshot, GitError
from revenant.domain.model import Contract, TestFile


# ── list_commits ─────────────────────────────────────────────────────────────

GIT_LOG_OUTPUT = (
    "abc123def4567890 1700000000\n"
    "111aaa222bbb3333 1699000000\n"
    "deadbeefcafe1234 1698000000\n"
)


def test_list_commits_returns_list_of_tuples(tmp_path):
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(stdout=GIT_LOG_OUTPUT, returncode=0)
        result = list_commits(tmp_path, n=3)
    assert isinstance(result, list)
    assert len(result) == 3
    # 각 항목은 (str, float) 튜플
    for item in result:
        assert isinstance(item, tuple) and len(item) == 2
        assert isinstance(item[0], str)
        assert isinstance(item[1], float)


def test_list_commits_sorted_newest_first(tmp_path):
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(stdout=GIT_LOG_OUTPUT, returncode=0)
        result = list_commits(tmp_path, n=3)
    epochs = [r[1] for r in result]
    assert epochs == sorted(epochs, reverse=True)


def test_list_commits_respects_n_limit(tmp_path):
    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(stdout=GIT_LOG_OUTPUT, returncode=0)
        list_commits(tmp_path, n=5)
    call_args = mock_run.call_args
    cmd = call_args[0][0]
    assert "-n" in cmd or any("5" in str(a) for a in cmd)


def test_list_commits_raises_git_error_on_failure(tmp_path):
    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = subprocess.CalledProcessError(128, "git")
        with pytest.raises(GitError):
            list_commits(tmp_path, n=3)


# ── load_snapshot ─────────────────────────────────────────────────────────────

TREE_OUTPUT_SPEC = "SPEC-alpha.md\nSPEC-beta.md\n"
TREE_OUTPUT_TEST = "test_alpha.py\ntest_beta.py\n"
TREE_OUTPUT_EMPTY = ""

CONTENT_SPEC_ALPHA = "# SPEC-alpha 내용\n"
CONTENT_SPEC_BETA = "# SPEC-beta 내용\n"
CONTENT_TEST_ALPHA = "# test_alpha: SPEC-alpha\n"
CONTENT_TEST_BETA = "# test_beta: SPEC-beta\n"


def _make_show_side_effect(spec_subdir="specs", test_subdir="tests"):
    """git show 호출을 모방하는 side_effect 함수."""
    def side_effect(cmd, **kwargs):
        # cmd 는 list
        path_arg = cmd[-1]  # 마지막 인자가 <hash>:<path> 또는 <hash>:<subdir>
        mock = MagicMock()
        mock.returncode = 0

        if path_arg.endswith(f":{spec_subdir}"):
            mock.stdout = TREE_OUTPUT_SPEC
        elif path_arg.endswith(f":{test_subdir}"):
            mock.stdout = TREE_OUTPUT_TEST
        elif "SPEC-alpha" in path_arg and not path_arg.endswith(spec_subdir):
            if "--format" in cmd:
                mock.stdout = "1700000001\n"
            else:
                mock.stdout = CONTENT_SPEC_ALPHA
        elif "SPEC-beta" in path_arg and not path_arg.endswith(spec_subdir):
            if "--format" in cmd:
                mock.stdout = "1700000002\n"
            else:
                mock.stdout = CONTENT_SPEC_BETA
        elif "test_alpha" in path_arg:
            if "--format" in cmd:
                mock.stdout = "1699000001\n"
            else:
                mock.stdout = CONTENT_TEST_ALPHA
        elif "test_beta" in path_arg:
            if "--format" in cmd:
                mock.stdout = "1699000002\n"
            else:
                mock.stdout = CONTENT_TEST_BETA
        else:
            mock.stdout = ""
        return mock
    return side_effect


def test_load_snapshot_returns_contracts_and_tests(tmp_path):
    with patch("subprocess.run", side_effect=_make_show_side_effect()):
        contracts, tests = load_snapshot(tmp_path, "abc123", "specs", "tests", loose=False)
    assert len(contracts) == 2
    assert len(tests) == 2
    assert all(isinstance(c, Contract) for c in contracts)
    assert all(isinstance(t, TestFile) for t in tests)


def test_load_snapshot_spec_names(tmp_path):
    with patch("subprocess.run", side_effect=_make_show_side_effect()):
        contracts, _ = load_snapshot(tmp_path, "abc123", "specs", "tests", loose=False)
    names = {c.name for c in contracts}
    assert "SPEC-alpha" in names
    assert "SPEC-beta" in names


def test_load_snapshot_test_names(tmp_path):
    with patch("subprocess.run", side_effect=_make_show_side_effect()):
        _, tests = load_snapshot(tmp_path, "abc123", "specs", "tests", loose=False)
    names = {t.name for t in tests}
    assert "test_alpha.py" in names
    assert "test_beta.py" in names


def test_load_snapshot_empty_tree_returns_empty_lists(tmp_path):
    def empty_side_effect(cmd, **kwargs):
        mock = MagicMock()
        mock.returncode = 0
        mock.stdout = ""
        return mock

    with patch("subprocess.run", side_effect=empty_side_effect):
        contracts, tests = load_snapshot(tmp_path, "abc123", "specs", "tests", loose=False)
    assert contracts == []
    assert tests == []
