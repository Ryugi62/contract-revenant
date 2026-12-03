"""Requirement 13 — a long haunted report stays navigable (.kiro/specs/haunted-report)."""
import re

from revenant.application.haunt import CriterionDetail, GhostEntry, HauntData, render_haunt_report


def _report(ghosts_per_feature):
    ghosts = [GhostEntry(CriterionDetail(id=f"{f}#{i}.1", feature=f, text=f"WHEN {f} {i}", changed_at=0.0))
              for f, k in ghosts_per_feature.items() for i in range(1, k + 1)]
    return render_haunt_report(HauntData(total_criteria=len(ghosts) + 1, ghost_entries=ghosts,
                                         expired_entries=[], test_count=3, drift_data=[]))


# Feature: haunted-report
# Validates: Requirements 13.1
def test_feature_groups_are_collapsed_details_with_counts():
    html = _report({"alpha": 2, "beta": 3})
    groups = re.findall(r"<details(?P<attrs>[^>]*)>\s*<summary>(?P<s>[^<]*)</summary>", html)
    assert [s for _, s in groups if "ghost" in s] == ["alpha — 2 ghosts", "beta — 3 ghosts"]
    assert all("open" not in attrs for attrs, s in groups if "ghost" in s)


# Feature: haunted-report
# Validates: Requirements 13.2
def test_jump_list_right_after_hero_links_every_section():
    html = _report({"alpha": 1})
    hero_end = html.index("</section>", html.index('class="hero"'))
    nav = html[hero_end:html.index('class="graveyard"')]
    for anchor in ("#graveyard", "#candles", "#drift-curve", "#exorcise"):
        assert f'href="{anchor}"' in nav, anchor
        assert f'id="{anchor[1:]}"' in html, anchor


# Feature: haunted-report
# Validates: Requirements 13.3
def test_back_to_top_link_without_javascript():
    html = _report({"alpha": 1})
    assert 'id="top"' in html
    assert re.search(r'<a[^>]*href="#top"[^>]*aria-label="Back to top"', html)
    assert re.search(r"\.to-top\s*\{[^}]*position:\s*fixed", html)
    assert "<script" not in html


# Feature: haunted-report
# Validates: Requirements 13.4
def test_tombstones_are_headstones_in_a_grid():
    html = _report({"alpha": 1})
    rule = re.search(r"\.tombstone\s*\{([^}]*)\}", html).group(1)
    assert re.search(r"border-radius:\s*\S+\s+\S+\s+0\S*\s+0", rule), rule
    assert re.search(r"display:\s*grid", html)


def _lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _ratio(a, b):
    hi, lo = sorted([_lum(a), _lum(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# Feature: haunted-report
# Validates: Requirements 2.5
def test_criterion_id_text_meets_wcag_aa_on_tombstone():
    html = _report({"alpha": 1})
    rule = re.search(r"\n\.criterion-id\s*\{([^}]*)\}", html).group(1)
    colour = re.search(r"color:\s*(#[0-9a-fA-F]{6})", rule).group(1)
    assert _ratio(colour, "#0d0f14") >= 4.5, colour
