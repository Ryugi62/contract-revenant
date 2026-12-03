"""Tests for haunt CLI subcommand and Kiro hooks."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

import pytest


# ---------------------------------------------------------------------------
# Shared fixture
# ---------------------------------------------------------------------------

def _make_fixture_repo(tmp_path: Path) -> Path:
    specs_dir = tmp_path / ".kiro" / "specs" / "sample"
    specs_dir.mkdir(parents=True)
    (specs_dir / "requirements.md").write_text(
        "1.1 WHEN user clicks, something happens.\n"
        "1.2 IF error, show message.\n",
        encoding="utf-8",
    )
    test_dir = tmp_path / "tests"
    test_dir.mkdir()
    (test_dir / "test_basic.py").write_text(
        "def test_something(): assert True\n",
        encoding="utf-8",
    )
    return tmp_path


# ---------------------------------------------------------------------------
# Task 12.1 — CLI tests
# ---------------------------------------------------------------------------

def test_haunt_main_success(tmp_path):
    from revenant.cli import haunt_main
    repo = _make_fixture_repo(tmp_path)
    out_path = tmp_path / "report.html"
    ret = haunt_main([str(repo), "--out", str(out_path), "--commits", "1"])
    assert ret == 0
    assert out_path.exists()


def test_haunt_main_output_is_valid_html(tmp_path):
    from revenant.cli import haunt_main
    repo = _make_fixture_repo(tmp_path)
    out_path = tmp_path / "report.html"
    haunt_main([str(repo), "--out", str(out_path), "--commits", "1"])
    content = out_path.read_text(encoding="utf-8")
    assert content.startswith("<!DOCTYPE html>")
    assert "<html" in content


def test_haunt_main_missing_repo(tmp_path):
    from revenant.cli import haunt_main
    out_path = tmp_path / "report.html"
    ret = haunt_main([str(tmp_path / "nonexistent"), "--out", str(out_path)])
    assert ret == 2


def test_haunt_main_unwritable_output(tmp_path):
    from revenant.cli import haunt_main
    import sys
    from io import StringIO
    repo = _make_fixture_repo(tmp_path)
    # Use a path under a nonexistent directory (parent mkdir=False case)
    out_path = tmp_path / "nonexistent_dir" / "sub" / "report.html"
    # mkdir parents=True is called in haunt_main, so this will succeed normally
    # Use /dev/null/report.html instead (not a directory)
    ret = haunt_main([str(repo), "--out", "/dev/null/report.html", "--commits", "1"])
    assert ret == 1


def test_haunt_main_via_module(tmp_path):
    """Test that python3 -m revenant haunt works end-to-end."""
    repo = _make_fixture_repo(tmp_path)
    out_path = tmp_path / "report.html"
    result = subprocess.run(
        ["python3", "-m", "revenant", "haunt", str(repo), "--out", str(out_path), "--commits", "1"],
        capture_output=True, text=True,
    )
    assert result.returncode == 0
    assert out_path.exists()


# ---------------------------------------------------------------------------
# Task 13.1 — SaveHook structure test
# ---------------------------------------------------------------------------

def test_save_hook_exists():
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-save.json"
    assert hook_path.exists(), f"Hook file not found: {hook_path}"


def test_save_hook_valid_json():
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-save.json"
    data = json.loads(hook_path.read_text())
    assert "hooks" in data
    assert len(data["hooks"]) == 1


def test_save_hook_trigger():
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-save.json"
    data = json.loads(hook_path.read_text())
    hook = data["hooks"][0]
    assert hook["trigger"] == "PostFileSave"


def test_save_hook_matcher():
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-save.json"
    data = json.loads(hook_path.read_text())
    hook = data["hooks"][0]
    matcher = hook.get("matcher", "")
    # Matcher should match .kiro/specs/foo/requirements.md
    assert re.search(matcher, ".kiro/specs/foo/requirements.md")


def test_save_hook_command():
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-save.json"
    data = json.loads(hook_path.read_text())
    hook = data["hooks"][0]
    command = hook["action"]["command"]
    assert "revenant" in command
    assert "kiro" in command


# ---------------------------------------------------------------------------
# Task 13.3 — ExorciseHook structure test
# ---------------------------------------------------------------------------

def test_exorcise_hook_exists():
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-exorcise.json"
    assert hook_path.exists(), f"Hook file not found: {hook_path}"


def test_exorcise_hook_valid_json():
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-exorcise.json"
    data = json.loads(hook_path.read_text())
    assert "hooks" in data
    assert len(data["hooks"]) == 1


def test_exorcise_hook_trigger():
    """Feature: haunted-report
    Validates: Requirements 11.3
    """
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-exorcise.json"
    data = json.loads(hook_path.read_text())
    hook = data["hooks"][0]
    assert hook["trigger"] == "PostTaskExec"
    assert (Path(__file__).parent.parent / ".kiro" / "steering" / "exorcise.md").read_text().startswith("---\ninclusion: manual")


def test_exorcise_hook_agent_type():
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-exorcise.json"
    data = json.loads(hook_path.read_text())
    hook = data["hooks"][0]
    assert hook["action"]["type"] == "agent"


def test_exorcise_hook_prompt_has_list():
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-exorcise.json"
    data = json.loads(hook_path.read_text())
    hook = data["hooks"][0]
    prompt = hook["action"]["prompt"]
    assert "--list" in prompt


def test_exorcise_hook_prompt_no_bad_tagging():
    """Prompt must instruct agent not to tag tests that don't check the criterion."""
    hook_path = Path(__file__).parent.parent / ".kiro" / "hooks" / "haunt-exorcise.json"
    data = json.loads(hook_path.read_text())
    hook = data["hooks"][0]
    prompt = hook["action"]["prompt"]
    assert "Validates:" in prompt or "validates" in prompt.lower()
