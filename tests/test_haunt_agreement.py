"""Requirement 14 — the haunted report agrees with itself and leads to a run (.kiro/specs/haunted-report)."""
import os
import re
import subprocess
from pathlib import Path

from revenant.adapters.haunt_data import HauntAdapter
from revenant.application.haunt import (CriterionDetail, ExpiredEntry, GhostEntry, HauntData,
                                        render_haunt_report)
from revenant.application.drift import CommitResult


def _git(repo, *args, when):
    env = dict(os.environ, GIT_AUTHOR_DATE=f"@{when} +0000", GIT_COMMITTER_DATE=f"@{when} +0000")
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


# Feature: haunted-report
# Validates: Requirements 14.1
def test_newest_drift_point_matches_the_report(tmp_path):
    spec = tmp_path / ".kiro" / "specs" / "alpha"
    spec.mkdir(parents=True)
    (tmp_path / "tests").mkdir()
    req = spec / "requirements.md"
    req.write_text("### Requirement 1: A\n\n1. WHEN a THEN b\n2. WHEN c THEN d\n")
    _git(tmp_path, "init", "-q", when=1_000_000)
    _git(tmp_path, "config", "user.email", "t@t", when=1_000_000)
    _git(tmp_path, "config", "user.name", "t", when=1_000_000)
    _git(tmp_path, "add", ".", when=1_000_000)
    _git(tmp_path, "commit", "-qm", "spec", when=1_000_000)
    (tmp_path / "tests" / "test_a.py").write_text(
        "# Feature: alpha\n# Validates: Requirements 1.1, 1.2\ndef test_a():\n    assert True\n")
    _git(tmp_path, "add", ".", when=2_000_000)
    _git(tmp_path, "commit", "-qm", "tests", when=2_000_000)
    # Only criterion 1.2 changes after its test: one expired, not two.
    req.write_text("### Requirement 1: A\n\n1. WHEN a THEN b\n2. WHEN c THEN e\n")
    _git(tmp_path, "add", ".", when=3_000_000)
    _git(tmp_path, "commit", "-qm", "edit 1.2", when=3_000_000)

    data = HauntAdapter(tmp_path).load_haunt_data(commits=5)
    newest = max(data.drift_data, key=lambda r: r.commit_epoch)
    assert len(data.expired_entries) == 1
    assert (newest.ghost_count, newest.expired_count) == (len(data.ghost_entries), len(data.expired_entries))


def _data(drift=(), ghosts=(), expired=()):
    return HauntData(total_criteria=len(ghosts) + len(expired) + 1, ghost_entries=list(ghosts),
                     expired_entries=list(expired), test_count=3, drift_data=list(drift))


def _crit(cid, text="WHEN a THEN b"):
    return CriterionDetail(id=cid, feature=cid.split("#")[0], text=text, changed_at=0.0)


# Feature: haunted-report
# Validates: Requirements 14.2
def test_drift_curve_labels_newest_point_and_differs_without_colour():
    html = render_haunt_report(_data(drift=[CommitResult("a", 1.0, 10, 2), CommitResult("b", 2.0, 7, 3)]))
    svg = html[html.index("<svg"):html.index("</svg>")]
    assert 'role="img"' in svg
    label = re.search(r'aria-label="([^"]*)"', svg).group(1)
    assert "7 ghosts" in label and "3 expired" in label
    assert re.search(r">\s*7 ghosts\s*<", svg) and re.search(r">\s*3 expired\s*<", svg)
    assert re.search(r'<polyline[^>]*stroke-dasharray', svg)


# Feature: haunted-report
# Validates: Requirements 14.3
def test_truncated_epitaph_can_be_read_in_full():
    long = "WHEN " + "x" * 120 + " THEN the end"
    html = render_haunt_report(_data(ghosts=[GhostEntry(_crit("alpha#1.1", long))]))
    m = re.search(r"<details[^>]*>\s*<summary>Read all</summary>\s*<p>([^<]*)</p>", html)
    assert m and m.group(1) == long
    short = render_haunt_report(_data(ghosts=[GhostEntry(_crit("alpha#1.1"))]))
    assert "Read all" not in short


# Feature: haunted-report
# Validates: Requirements 14.4
def test_criteria_are_ordered_numerically():
    ids = ["alpha#10.1", "alpha#2.1", "alpha#1.6"]
    html = render_haunt_report(_data(ghosts=[GhostEntry(_crit(i)) for i in ids]))
    shown = re.findall(r'class="criterion-id">(alpha#[\d.]+)<', html)
    assert shown == ["alpha#1.6", "alpha#2.1", "alpha#10.1"]


# Feature: haunted-report
# Validates: Requirements 14.5
def test_footer_links_repo_and_shows_command():
    html = render_haunt_report(_data())
    footer = html[html.index("<footer"):html.index("</footer>")]
    assert 'href="https://github.com/Ryugi62/contract-revenant"' in footer
    assert "python3 -m revenant haunt . --out report.html" in footer


def _lum(hex_):
    c = [int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


# Feature: haunted-report
# Validates: Requirements 14.6
def test_expired_hue_is_a_readable_flame_not_green():
    html = render_haunt_report(_data())
    expired = re.search(r"--color-expired:\s*(#[0-9a-fA-F]{6})", html).group(1)
    ghost = re.search(r"--color-ghost:\s*(#[0-9a-fA-F]{6})", html).group(1)
    r, g, b = (int(expired[i:i + 2], 16) for i in (1, 3, 5))
    assert r > g > b, expired  # warm flame: red-dominant, not green
    assert expired.lower() != ghost.lower()
    hi, lo = sorted((_lum(expired), _lum("#0d0f14")), reverse=True)
    assert (hi + 0.05) / (lo + 0.05) >= 4.5


# Feature: haunted-report
# Validates: Requirements 14.7
def test_primary_action_sits_under_the_ghost_line():
    html = render_haunt_report(_data())
    hero = html[html.index('class="hero"'):html.index("</section>", html.index('class="hero"'))]
    after_line = hero[hero.index("hero-line"):]
    assert 'href="https://github.com/Ryugi62/contract-revenant"' in after_line
    assert 'href="#run"' in after_line
    assert 'id="run"' in html[html.index("<footer"):]


# Feature: haunted-report
# Validates: Requirements 2.5
def test_hover_states_keep_aa_contrast():
    html = render_haunt_report(_data())
    for sel in (r"\.to-top:hover", r"\.cta:hover"):
        rule = re.search(sel + r"[^{]*\{([^}]*)\}", html).group(1)
        bg = re.search(r"background-color:\s*(#[0-9a-fA-F]{6})", rule).group(1)
        fg = re.search(r"(?<!-)color:\s*(#[0-9a-fA-F]{6})", rule)
        fg = fg.group(1) if fg else "#ffffff"
        hi, lo = sorted((_lum(fg), _lum(bg)), reverse=True)
        assert (hi + 0.05) / (lo + 0.05) >= 4.5, (sel, fg, bg)
