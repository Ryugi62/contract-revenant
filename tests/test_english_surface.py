"""Everything a judge or user reads is English (.kiro/steering/language.md:
"User-facing output is English").

Surfaces checked: every sub-command's --help, the base audit text output,
the drift-curve legend, and the acceptance criteria the haunted report prints
(.kiro/specs/*/requirements.md).
"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

from revenant.application.drift import render_bar
from revenant.application.report import render
from revenant.domain.audit import audit
from revenant.domain.model import Contract, TestFile

ROOT = Path(__file__).resolve().parents[1]
HANGUL = re.compile(r"[가-힣]")


@pytest.mark.parametrize("argv", [
    ["--help"],
    ["drift-curve", "--help"],
    ["kiro", "--help"],
    ["haunt", "--help"],
    ["report", "--help"],
])
def test_help_is_english(argv):
    out = subprocess.run([sys.executable, "-m", "revenant", *argv],
                         capture_output=True, text=True, cwd=ROOT).stdout
    assert out.strip(), argv
    assert not HANGUL.findall(out), (argv, out)


def test_base_text_report_is_english():
    rep = audit([Contract(name="SPEC-a", changed_at=2.0), Contract(name="SPEC-b", changed_at=1.0)],
                [TestFile(name="test_a.py", text="SPEC-a", changed_at=1.0)])
    text = render(rep)
    assert not HANGUL.findall(text), text
    assert "ghost" in text.lower() and "expired" in text.lower()


def test_drift_legend_is_english():
    assert not HANGUL.findall(render_bar([]))


def test_kiro_requirements_are_english():
    bad = {}
    for req in sorted((ROOT / ".kiro" / "specs").glob("*/requirements.md")):
        hits = [l for l in req.read_text(encoding="utf-8").splitlines() if HANGUL.search(l)]
        if hits:
            bad[req.parent.name] = len(hits)
    assert bad == {}, bad
