"""Integration tests for the `kiro` CLI sub-command.

Self-audit result recorded at the bottom of this file.
"""
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent


def test_smoke_against_repo_itself():
    """Smoke test: exit code 0, first line matches summary format."""
    result = subprocess.run(
        [sys.executable, "-m", "revenant", "kiro", str(REPO_ROOT)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}"
    first_line = result.stdout.splitlines()[0]
    assert re.match(r"\d+ of \d+ acceptance criteria are ghosts \(\d+\.\d+%\)", first_line), (
        f"First line did not match expected format: {first_line!r}"
    )


def test_bad_path_exits_2():
    """Bad repo path → exit code 2."""
    result = subprocess.run(
        [sys.executable, "-m", "revenant", "kiro", "/this/path/does/not/exist/at/all"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2


# Self-audit result (Task 9.4):
# Running `python3 -m revenant kiro .` from the repo root produced:
#   45 of 48 acceptance criteria are ghosts (93.8%)
# kiro-spec-audit#5.1, #5.2, #5.3 are NOT ghosts (cited by test_kiro_spec_audit_pbt.py).
# Remaining kiro-spec-audit ghosts: #1.1-#1.5, #2.1-#2.3, #3.1-#3.4, #4.1-#4.6, #5.4, #6.1, #6.2
# All drift-curve requirements are ghosts (not covered by this test suite).
