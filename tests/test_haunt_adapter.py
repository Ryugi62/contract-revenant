"""Tests for revenant/adapters/haunt_data.py — HauntAdapter."""
import os
import subprocess
import tempfile
from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# Task 10.1 — criterion text parsing tests
# ---------------------------------------------------------------------------

def _parse_format_a_fixture():
    return "1.1 WHEN the user submits a valid form, the system saves the data."


def _parse_format_b_fixture():
    lines = [
        "### Requirement 3",
        "",
        "1. WHEN something important happens, the system does the right thing.",
        "2. IF the user is logged in, show the dashboard.",
    ]
    return "\n".join(lines)


def test_format_a_criterion_id():
    from revenant.adapters.haunt_data import HauntAdapter
    from pathlib import Path
    adapter = HauntAdapter.__new__(HauntAdapter)
    crit_id, text = adapter._parse_criterion_line("1.1 WHEN x happens", "A")
    assert crit_id == "1.1"


def test_format_a_criterion_text_stripped():
    from revenant.adapters.haunt_data import HauntAdapter
    adapter = HauntAdapter.__new__(HauntAdapter)
    crit_id, text = adapter._parse_criterion_line("1.1 WHEN the user submits a form.", "A")
    assert text == "WHEN the user submits a form."
    assert not text.startswith("1.1")


def test_format_b_criterion_id():
    from revenant.adapters.haunt_data import HauntAdapter
    adapter = HauntAdapter.__new__(HauntAdapter)
    crit_id, text = adapter._parse_criterion_line("1. WHEN something happens.", "B", req_num="3")
    assert crit_id == "3.1"


def test_format_b_criterion_text_stripped():
    from revenant.adapters.haunt_data import HauntAdapter
    adapter = HauntAdapter.__new__(HauntAdapter)
    crit_id, text = adapter._parse_criterion_line("1. WHEN something happens.", "B", req_num="3")
    assert text == "WHEN something happens."
    assert not text.startswith("1.")


def test_format_a_full_text_preserved():
    """Adapter must NOT truncate; full sentence must be stored."""
    from revenant.adapters.haunt_data import HauntAdapter
    adapter = HauntAdapter.__new__(HauntAdapter)
    long_text = "WHEN " + "x" * 200
    crit_id, text = adapter._parse_criterion_line(f"2.1 {long_text}", "A")
    assert len(text) == len(long_text)


def test_format_b_no_match_returns_empty():
    from revenant.adapters.haunt_data import HauntAdapter
    adapter = HauntAdapter.__new__(HauntAdapter)
    crit_id, text = adapter._parse_criterion_line("random line", "A")
    assert crit_id == ""
    assert text == ""


# ---------------------------------------------------------------------------
# Task 11.1 — load_haunt_data integration tests
# ---------------------------------------------------------------------------

def _make_fixture_repo(tmp_path: Path, include_git: bool = False) -> Path:
    """Create a minimal fixture repo structure."""
    specs_dir = tmp_path / ".kiro" / "specs" / "sample-feature"
    specs_dir.mkdir(parents=True)
    
    req_file = specs_dir / "requirements.md"
    req_file.write_text(
        "# Requirements\n\n"
        "1.1 WHEN the user clicks submit, the form is validated.\n"
        "1.2 IF validation fails, show error messages.\n",
        encoding="utf-8",
    )
    
    test_dir = tmp_path / "tests"
    test_dir.mkdir()
    test_file = test_dir / "test_sample.py"
    test_file.write_text(
        "def test_something():\n    assert True\n",
        encoding="utf-8",
    )
    
    if include_git:
        subprocess.run(["git", "init", str(tmp_path)], capture_output=True)
        subprocess.run(
            ["git", "-C", str(tmp_path), "config", "user.email", "test@test.com"],
            capture_output=True,
        )
        subprocess.run(
            ["git", "-C", str(tmp_path), "config", "user.name", "Test"],
            capture_output=True,
        )
        subprocess.run(
            ["git", "-C", str(tmp_path), "add", "."],
            capture_output=True,
        )
        subprocess.run(
            ["git", "-C", str(tmp_path), "commit", "-m", "init"],
            capture_output=True,
        )
    
    return tmp_path


def test_load_haunt_data_returns_haunt_data(tmp_path):
    from revenant.adapters.haunt_data import HauntAdapter
    from revenant.application.haunt import HauntData
    repo = _make_fixture_repo(tmp_path)
    adapter = HauntAdapter(repo)
    data = adapter.load_haunt_data(commits=1, loose=False)
    assert isinstance(data, HauntData)


def test_load_haunt_data_total_criteria(tmp_path):
    from revenant.adapters.haunt_data import HauntAdapter
    repo = _make_fixture_repo(tmp_path)
    adapter = HauntAdapter(repo)
    data = adapter.load_haunt_data(commits=1, loose=False)
    assert data.total_criteria == 2


def test_load_haunt_data_ghost_entries(tmp_path):
    from revenant.adapters.haunt_data import HauntAdapter
    repo = _make_fixture_repo(tmp_path)
    adapter = HauntAdapter(repo)
    data = adapter.load_haunt_data(commits=1, loose=False)
    # Both criteria should be ghosts (test file doesn't cite them)
    assert len(data.ghost_entries) == 2


def test_load_haunt_data_test_count(tmp_path):
    from revenant.adapters.haunt_data import HauntAdapter
    repo = _make_fixture_repo(tmp_path)
    adapter = HauntAdapter(repo)
    data = adapter.load_haunt_data(commits=1, loose=False)
    assert data.test_count >= 1


def test_load_haunt_data_missing_specs_dir(tmp_path):
    """When .kiro/specs is missing, should return empty HauntData gracefully."""
    from revenant.adapters.haunt_data import HauntAdapter
    adapter = HauntAdapter(tmp_path)
    data = adapter.load_haunt_data(commits=1, loose=False)
    assert data.total_criteria == 0
    assert data.ghost_entries == []


def test_criterion_text_preserved(tmp_path):
    """Criterion text must be stored without truncation."""
    from revenant.adapters.haunt_data import HauntAdapter
    specs_dir = tmp_path / ".kiro" / "specs" / "feat"
    specs_dir.mkdir(parents=True)
    long_sentence = "WHEN " + "x" * 200 + " then the system does nothing special at all."
    (specs_dir / "requirements.md").write_text(
        f"1.1 {long_sentence}\n", encoding="utf-8"
    )
    adapter = HauntAdapter(tmp_path)
    details = adapter._load_criterion_details()
    assert len(details) == 1
    key = list(details.keys())[0]
    assert details[key].text == long_sentence


# ---------------------------------------------------------------------------
# Task 11.4 — drift curve integration test (with git)
# ---------------------------------------------------------------------------

def test_compute_drift_curve_with_git(tmp_path):
    from revenant.adapters.haunt_data import HauntAdapter
    repo = _make_fixture_repo(tmp_path, include_git=True)
    adapter = HauntAdapter(repo)
    results = adapter._compute_drift_curve(commits=5, loose=False)
    # Should return at most 5 results (may be 1 since only 1 commit)
    assert len(results) <= 5
    # Each is a CommitResult
    from revenant.application.drift import CommitResult
    for r in results:
        assert isinstance(r, CommitResult)


def test_compute_drift_curve_no_git(tmp_path):
    """Non-git repo: drift curve should return empty list gracefully."""
    from revenant.adapters.haunt_data import HauntAdapter
    adapter = HauntAdapter(tmp_path)
    results = adapter._compute_drift_curve(commits=3, loose=False)
    assert results == []
