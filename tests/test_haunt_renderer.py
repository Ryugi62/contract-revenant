"""Tests for revenant/application/haunt.py — renderer and utilities.

Work order: each test is written here first (red), then implementation makes it green.
"""
import re
import pytest
from hypothesis import given, settings, assume
import hypothesis.strategies as st


# ---------------------------------------------------------------------------
# Task 1.1 — dataclass structure tests (must fail until 1.2 implements them)
# ---------------------------------------------------------------------------

def test_criterion_detail_constructible():
    from revenant.application.haunt import CriterionDetail
    cd = CriterionDetail(id="feat#1.1", feature="feat", text="WHEN x", changed_at=0.0)
    assert cd.id == "feat#1.1"
    assert cd.feature == "feat"
    assert cd.text == "WHEN x"
    assert cd.changed_at == 0.0


def test_ghost_entry_constructible():
    from revenant.application.haunt import CriterionDetail, GhostEntry
    cd = CriterionDetail(id="feat#1.1", feature="feat", text="WHEN x", changed_at=0.0)
    ge = GhostEntry(detail=cd)
    assert ge.detail is cd


def test_expired_entry_constructible():
    from revenant.application.haunt import CriterionDetail, ExpiredEntry
    cd = CriterionDetail(id="feat#1.2", feature="feat", text="IF y", changed_at=1.0)
    ee = ExpiredEntry(detail=cd, gap_days=3.5)
    assert ee.detail is cd
    assert ee.gap_days == 3.5


def test_haunt_data_constructible():
    from revenant.application.haunt import (
        CriterionDetail, GhostEntry, ExpiredEntry, HauntData
    )
    from revenant.application.drift import CommitResult
    cd = CriterionDetail(id="f#1.1", feature="f", text="WHEN z", changed_at=0.0)
    hd = HauntData(
        total_criteria=5,
        ghost_entries=[GhostEntry(detail=cd)],
        expired_entries=[ExpiredEntry(detail=cd, gap_days=1.0)],
        test_count=10,
        drift_data=[CommitResult(commit_hash="abc", commit_epoch=0.0, ghost_count=1, expired_count=0)],
    )
    assert hd.total_criteria == 5
    assert len(hd.ghost_entries) == 1
    assert len(hd.expired_entries) == 1
    assert hd.test_count == 10
    assert len(hd.drift_data) == 1


# ---------------------------------------------------------------------------
# Task 2.1 — html_escape and truncate_text unit tests
# ---------------------------------------------------------------------------

def test_html_escape_ampersand():
    from revenant.application.haunt import html_escape
    assert html_escape("a & b") == "a &amp; b"


def test_html_escape_lt_gt():
    from revenant.application.haunt import html_escape
    assert "&lt;" in html_escape("<")
    assert "&gt;" in html_escape(">")


def test_html_escape_quote():
    from revenant.application.haunt import html_escape
    assert html_escape('"x"') == "&quot;x&quot;"


def test_html_escape_xss():
    from revenant.application.haunt import html_escape
    result = html_escape("<script>alert(1)</script>")
    assert "<script>" not in result
    assert "&lt;script&gt;" in result


def test_html_escape_ampersand_first():
    """& must be escaped before < so we don't double-escape &lt; into &amp;lt;"""
    from revenant.application.haunt import html_escape
    result = html_escape("&lt;")
    assert result == "&amp;lt;"


def test_truncate_text_short():
    from revenant.application.haunt import truncate_text
    assert truncate_text("hello") == "hello"


def test_truncate_text_exact_90():
    from revenant.application.haunt import truncate_text
    s = "x" * 90
    assert truncate_text(s) == s


def test_truncate_text_over_90():
    from revenant.application.haunt import truncate_text
    s = "a" * 100
    result = truncate_text(s)
    assert result == "a" * 90 + "…"


def test_truncate_text_ellipsis_only_when_needed():
    from revenant.application.haunt import truncate_text
    assert "…" not in truncate_text("short text")


# ---------------------------------------------------------------------------
# Task 2.3 — PBT: html_escape never leaves bare special chars
# ---------------------------------------------------------------------------

@given(text=st.text())
@settings(max_examples=500)
def test_pbt_html_escape_no_bare_specials(text):
    from revenant.application.haunt import html_escape
    result = html_escape(text)
    # No bare < or >
    assert "<" not in result
    assert ">" not in result
    # No bare & that isn't part of an entity
    # Every & in result must be followed by letters/# and end with ;
    for i, ch in enumerate(result):
        if ch == "&":
            rest = result[i:]
            assert re.match(r"&(amp|lt|gt|quot|#\d+|[A-Za-z]+);", rest), \
                f"Bare & found in: {result!r}"
    # No bare "
    assert '"' not in result


# ---------------------------------------------------------------------------
# Task 2.4 — PBT: truncate_text invariants
# ---------------------------------------------------------------------------

@given(text=st.text(min_size=0, max_size=200))
def test_pbt_truncate_invariants(text):
    from revenant.application.haunt import truncate_text
    result = truncate_text(text)
    # Result is always at most 91 chars (90 chars + ellipsis U+2026 = 1 char)
    assert len(result) <= 91
    if len(text) <= 90:
        assert result == text
    else:
        assert result == text[:90] + "…"


# ---------------------------------------------------------------------------
# Task 3.1 — render_haunt_report structural tests
# ---------------------------------------------------------------------------

def _minimal_haunt_data():
    from revenant.application.haunt import CriterionDetail, GhostEntry, ExpiredEntry, HauntData
    from revenant.application.drift import CommitResult
    return HauntData(
        total_criteria=10,
        ghost_entries=[],
        expired_entries=[],
        test_count=5,
        drift_data=[],
    )


def test_render_returns_string():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert isinstance(result, str)


def test_render_doctype():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert result.startswith("<!DOCTYPE html>")


def test_render_html_tag():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert "<html" in result


def test_render_all_palette_colours():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    for colour in ["#0d0f14", "#1a1d26", "#2e3245", "#c8cdd8",
                   "#e8ecf4", "#7c5cbf", "#9e6b4a", "#5a8a6e"]:
        assert colour in result, f"Missing palette colour {colour}"


def test_render_no_script_tag():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert "<script" not in result


def test_render_reduced_motion():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert "prefers-reduced-motion" in result
    assert "animation" in result


# ---------------------------------------------------------------------------
# Task 4.1 — hero section tests
# ---------------------------------------------------------------------------

def test_hero_line_basic():
    from revenant.application.haunt import CriterionDetail, GhostEntry, HauntData, render_haunt_report
    from revenant.application.drift import CommitResult
    cd = CriterionDetail(id="f#1.1", feature="f", text="WHEN x", changed_at=0.0)
    data = HauntData(
        total_criteria=10,
        ghost_entries=[GhostEntry(detail=cd)],
        expired_entries=[],
        test_count=7,
        drift_data=[],
    )
    result = render_haunt_report(data)
    assert "1 of 10 acceptance criteria are ghosts (10.0%)" in result


def test_hero_test_count():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert "5 test files scanned" in result


def test_hero_zero_criteria():
    from revenant.application.haunt import HauntData, render_haunt_report
    from revenant.application.drift import CommitResult
    data = HauntData(total_criteria=0, ghost_entries=[], expired_entries=[], test_count=0, drift_data=[])
    result = render_haunt_report(data)
    assert "0 of 0 acceptance criteria are ghosts (0.0%)" in result


def test_hero_appears_before_graveyard():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert result.index("hero") < result.index("graveyard")


def test_hero_appears_before_candles():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert result.index("hero") < result.index("candles")


def test_hero_appears_before_drift_curve():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert result.index("hero") < result.index("drift-curve")


# ---------------------------------------------------------------------------
# Task 4.3 — PBT hero percentage
# ---------------------------------------------------------------------------

@given(
    g=st.integers(0, 100),
    n=st.integers(1, 200),
)
def test_pbt_hero_percentage(g, n):
    assume(g <= n)
    from revenant.application.haunt import CriterionDetail, GhostEntry, HauntData, render_haunt_report
    from revenant.application.drift import CommitResult
    ghosts = [
        GhostEntry(detail=CriterionDetail(id=f"f#{i}.1", feature="f", text="WHEN x", changed_at=0.0))
        for i in range(g)
    ]
    data = HauntData(
        total_criteria=n,
        ghost_entries=ghosts,
        expired_entries=[],
        test_count=0,
        drift_data=[],
    )
    result = render_haunt_report(data)
    expected_pct = round(100 * g / n, 1)
    assert f"{g} of {n} acceptance criteria are ghosts ({expected_pct}%)" in result


# ---------------------------------------------------------------------------
# Task 4.4 — PBT hero appears first
# ---------------------------------------------------------------------------

@given(
    total=st.integers(0, 50),
    test_count=st.integers(0, 50),
)
def test_pbt_hero_appears_first(total, test_count):
    from revenant.application.haunt import HauntData, render_haunt_report
    data = HauntData(
        total_criteria=total,
        ghost_entries=[],
        expired_entries=[],
        test_count=test_count,
        drift_data=[],
    )
    result = render_haunt_report(data)
    sections = ["hero", "graveyard", "candles", "drift-curve", "exorcise-guide"]
    hero_pos = result.index("hero")
    for section in sections[1:]:
        assert hero_pos < result.index(section)


# ---------------------------------------------------------------------------
# Task 4.5 — PBT test count display
# ---------------------------------------------------------------------------

@given(t=st.integers(0, 500))
def test_pbt_test_count_display(t):
    from revenant.application.haunt import HauntData, render_haunt_report
    data = HauntData(
        total_criteria=0,
        ghost_entries=[],
        expired_entries=[],
        test_count=t,
        drift_data=[],
    )
    result = render_haunt_report(data)
    assert f"{t} test files scanned" in result


# ---------------------------------------------------------------------------
# Task 5.1 — graveyard section tests
# ---------------------------------------------------------------------------

def _make_ghost(feature, crit_id, text):
    from revenant.application.haunt import CriterionDetail, GhostEntry
    return GhostEntry(detail=CriterionDetail(id=f"{feature}#{crit_id}", feature=feature, text=text, changed_at=0.0))


def _make_haunt_data(ghosts=None, expired=None, total=None):
    from revenant.application.haunt import HauntData
    ghosts = ghosts or []
    expired = expired or []
    t = total if total is not None else len(ghosts)
    return _HauntData_with(total_criteria=t, ghost_entries=ghosts, expired_entries=expired)


def _HauntData_with(**kw):
    from revenant.application.haunt import HauntData
    defaults = dict(total_criteria=0, ghost_entries=[], expired_entries=[], test_count=0, drift_data=[])
    defaults.update(kw)
    return HauntData(**defaults)


def test_graveyard_one_tombstone_per_ghost():
    from revenant.application.haunt import render_haunt_report
    ghosts = [_make_ghost("feat", "1.1", "WHEN x"), _make_ghost("feat", "1.2", "IF y")]
    result = render_haunt_report(_HauntData_with(total_criteria=5, ghost_entries=ghosts))
    assert result.count('class="tombstone"') == 2


def test_graveyard_feature_groups_alphabetical():
    from revenant.application.haunt import render_haunt_report
    ghosts = [
        _make_ghost("zebra", "1.1", "WHEN x"),
        _make_ghost("alpha", "1.1", "WHEN y"),
    ]
    result = render_haunt_report(_HauntData_with(total_criteria=5, ghost_entries=ghosts))
    assert result.index("alpha") < result.index("zebra")


def test_graveyard_empty_message():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_HauntData_with(total_criteria=5))
    assert "No ghosts" in result


def test_graveyard_criterion_id_in_tombstone():
    from revenant.application.haunt import render_haunt_report
    ghosts = [_make_ghost("feat", "2.3", "WHEN something happens")]
    result = render_haunt_report(_HauntData_with(total_criteria=5, ghost_entries=ghosts))
    assert "feat#2.3" in result


def test_graveyard_criterion_id_lex_order():
    from revenant.application.haunt import render_haunt_report
    ghosts = [
        _make_ghost("feat", "2.1", "WHEN b"),
        _make_ghost("feat", "1.1", "WHEN a"),
    ]
    result = render_haunt_report(_HauntData_with(total_criteria=5, ghost_entries=ghosts))
    assert result.index("feat#1.1") < result.index("feat#2.1")


def test_graveyard_html_injection():
    from revenant.application.haunt import render_haunt_report
    ghosts = [_make_ghost("feat", "1.1", "<b>bold</b>")]
    result = render_haunt_report(_HauntData_with(total_criteria=5, ghost_entries=ghosts))
    assert "<b>" not in result
    assert "&lt;b&gt;" in result


# ---------------------------------------------------------------------------
# Task 6.1 — candles section tests
# ---------------------------------------------------------------------------

def _make_expired(feature, crit_id, text, gap_days):
    from revenant.application.haunt import CriterionDetail, ExpiredEntry
    return ExpiredEntry(
        detail=CriterionDetail(id=f"{feature}#{crit_id}", feature=feature, text=text, changed_at=0.0),
        gap_days=gap_days,
    )


def test_candles_one_entry_per_expired():
    from revenant.application.haunt import render_haunt_report
    expired = [_make_expired("feat", "1.1", "WHEN x", 5.0), _make_expired("feat", "1.2", "IF y", 2.0)]
    result = render_haunt_report(_HauntData_with(expired_entries=expired))
    # Each expired entry has its id shown
    assert "feat#1.1" in result
    assert "feat#1.2" in result


def test_candles_gap_label():
    from revenant.application.haunt import render_haunt_report
    expired = [_make_expired("feat", "1.1", "WHEN x", 7.0)]
    result = render_haunt_report(_HauntData_with(expired_entries=expired))
    assert "7 days" in result


def test_candles_sorted_descending():
    from revenant.application.haunt import render_haunt_report
    expired = [
        _make_expired("feat", "1.1", "WHEN x", 2.0),
        _make_expired("feat", "1.2", "IF y", 10.0),
    ]
    result = render_haunt_report(_HauntData_with(expired_entries=expired))
    assert result.index("feat#1.2") < result.index("feat#1.1")  # 10 days before 2 days


def test_candles_empty_message():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_HauntData_with())
    assert "No expired criteria" in result


# ---------------------------------------------------------------------------
# Task 7.1 — SVG drift curve tests
# ---------------------------------------------------------------------------

def _make_drift_data(n):
    from revenant.application.drift import CommitResult
    return [CommitResult(commit_hash=f"a{i}", commit_epoch=float(i), ghost_count=i, expired_count=max(0, i-1)) for i in range(n)]


def test_svg_present():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_HauntData_with(drift_data=_make_drift_data(5)))
    assert "<svg" in result
    assert "</svg>" in result


def test_svg_two_polylines():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_HauntData_with(drift_data=_make_drift_data(5)))
    assert result.count("<polyline") == 2


def test_svg_ghost_colour():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_HauntData_with(drift_data=_make_drift_data(5)))
    assert '#9e6b4a' in result


def test_svg_expired_colour():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_HauntData_with(drift_data=_make_drift_data(5)))
    assert '#5a8a6e' in result


def test_svg_axes_present():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_HauntData_with(drift_data=_make_drift_data(5)))
    assert "<line" in result
    assert "<text" in result


def test_svg_zero_data_no_error():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_HauntData_with(drift_data=[]))
    assert "<svg" in result


def test_svg_one_data_no_error():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_HauntData_with(drift_data=_make_drift_data(1)))
    assert "<svg" in result


# ---------------------------------------------------------------------------
# Task 8.1 — exorcise guide tests
# ---------------------------------------------------------------------------

def test_exorcise_guide_present():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert "exorcise-guide" in result


def test_exorcise_guide_after_drift_curve():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert result.index('class="drift-curve"') < result.index('class="exorcise-guide"')


def test_exorcise_guide_mentions_validates():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert "Validates: Requirements" in result


def test_exorcise_guide_mentions_feature_tag():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert "Feature:" in result


def test_exorcise_guide_accent_colour():
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    # Accent colour should appear near the guide box styles
    assert "#7c5cbf" in result


def test_exorcise_guide_points_to_real_kiro_mechanisms():
    # Feature: haunted-report
    # Validates: Requirements 8.2
    # Kiro 1.4 has no manual hook button; the guide must name the PostTaskExec
    # Ghost guard hook and the #exorcise steering file, not a nonexistent button.
    from revenant.application.haunt import render_haunt_report
    result = render_haunt_report(_minimal_haunt_data())
    assert "Exorcise Ghosts button" not in result
    assert "#exorcise" in result
    assert "Ghost guard" in result
