"""html-report 시험 — .kiro/specs/html-report/requirements.md (Feature: html-report)."""
import pathlib
import re

import pytest

from revenant.domain.audit import AuditReport
from revenant.application.drift import CommitResult
from revenant.application import html_report as hr
from revenant.cli import report_main


def _rep():
    return AuditReport(
        total=5,
        ghost_names=["SPEC-zeta", "SPEC-alpha"],
        verified_names=["SPEC-b", "SPEC-c", "SPEC-d"],
        expired_names=["SPEC-b", "SPEC-d"],
        expired_gaps_days=[1.5, 12.0],
    )


# Req 1 — first screen
def test_headline_counts_ghost_plus_expired():  # html-report#1.1
    assert hr.headline(_rep()) == "4 of 5 contracts (80.0%) can no longer be trusted"


def test_headline_is_first_text_in_body():  # html-report#1.1
    page = hr.render_html(_rep(), title="t")
    body = page.split("<body>", 1)[1]
    # only the one-line tool name (UX review r1 #2) may precede the headline
    first_el = re.match(r"\s*<main>\s*(?:<p class=\"tool\">.*?</p>)?\s*(<h1[^>]*>.*?</h1>)", body, re.S).group(1)
    assert re.sub(r"<[^>]+>", "", first_el) == hr.headline(_rep())


def test_five_figures_present():  # html-report#1.2
    page = hr.render_html(_rep(), title="t")
    for label in ["Contracts", "Ghost contracts", "Trusted", "Expired", "Median expiry gap (days)"]:
        assert label in page
    assert "6.8" in page  # median of 1.5 and 12.0 = 6.75 → 6.8


def test_zero_contracts():  # html-report#1.3
    page = hr.render_html(AuditReport(total=0), title="t")
    assert "0 of 0 contracts (0.0%)" in page
    assert "No contracts were found" in page


# Req 2 — lists
def test_expired_sorted_by_gap_desc():  # html-report#2.1
    page = hr.render_html(_rep(), title="t")
    assert page.index("SPEC-d") < page.index("SPEC-b", page.index("Expired contracts"))


def test_ghosts_sorted_by_name():  # html-report#2.2
    page = hr.render_html(_rep(), title="t")
    sec = page[page.index("Ghost contracts"):]
    assert sec.index("SPEC-alpha") < sec.index("SPEC-zeta")


def test_empty_list_says_none():  # html-report#2.3
    rep = AuditReport(total=1, verified_names=["SPEC-a"])
    page = hr.render_html(rep, title="t")
    assert page.count("None.") == 2


# Req 3 — safety
def test_names_and_title_escaped():  # html-report#3.1
    rep = AuditReport(total=1, ghost_names=["<script>alert(1)</script>"])
    page = hr.render_html(rep, title="<b>x</b>")
    assert "<script>alert" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page
    assert "&lt;b&gt;x&lt;/b&gt;" in page


def test_no_script_no_remote_refs():  # html-report#3.2
    rows = hr.parse_drift_csv("commit_hash,commit_date,ghost_count,expired_count\n"
                              "aaaaaaa,2026-11-01T00:00:00+09:00,3,1\n"
                              "bbbbbbb,2026-12-01T00:00:00+09:00,5,2\n")
    page = hr.render_html(_rep(), title="t", drift_rows=rows)
    assert "<script" not in page.lower()
    assert "http://" not in page and "https://" not in page


def test_redact_keeps_counts_and_hides_names():  # html-report#3.3
    red = hr.redact(_rep())
    assert (red.total, red.ghost_count, red.verified_count, red.expired_count) == (5, 2, 3, 2)
    page = hr.render_html(red, title="t")
    assert "SPEC-" not in page
    # stable: sorted originals alpha,b,c,d,zeta → 001..005
    assert red.ghost_names == ["contract-005", "contract-001"]
    assert dict(zip(red.expired_names, red.expired_gaps_days)) == {"contract-002": 1.5, "contract-004": 12.0}


# Req 4 — drift curve
def test_drift_csv_parse_keeps_file_order():  # html-report#4.1
    rows = hr.parse_drift_csv("commit_hash,commit_date,ghost_count,expired_count\n"
                              "bbb,2026-12-01T00:00:00+09:00,5,2\n"
                              "aaa,2026-11-01T00:00:00+09:00,3,1\n")
    assert [r.commit_hash for r in rows] == ["bbb", "aaa"]
    assert (rows[0].ghost_count, rows[0].expired_count) == (5, 2)


def test_drift_svg_has_points_and_date_labels():  # html-report#4.1
    rows = hr.parse_drift_csv("commit_hash,commit_date,ghost_count,expired_count\n"
                              "aaa,2026-11-01T00:00:00+09:00,3,1\n"
                              "bbb,2026-11-15T00:00:00+09:00,4,1\n"
                              "ccc,2026-12-01T00:00:00+09:00,5,2\n")
    svg = hr.drift_svg(rows)
    assert svg.startswith("<svg")
    assert svg.count("<circle") == 6  # 3 rows × 2 series
    assert "2026-11-01" in svg and "2026-12-01" in svg


def test_no_drift_section_without_rows():  # html-report#4.2
    assert "Drift curve" not in hr.render_html(_rep(), title="t")
    assert "Drift curve" not in hr.render_html(_rep(), title="t", drift_rows=[])


# Req 5 — CLI
def _dirs(tmp_path):
    s, t = tmp_path / "specs", tmp_path / "tests"
    s.mkdir(); t.mkdir()
    (s / "SPEC-a.md").write_text("a")
    (s / "SPEC-b.md").write_text("b")
    (t / "test_a.py").write_text("# SPEC-a\n")
    return s, t


def test_cli_writes_page_and_prints_headline(tmp_path, capsys):  # html-report#5.1
    s, t = _dirs(tmp_path)
    out = tmp_path / "site" / "index.html"
    assert report_main([str(s), str(t), "--out", str(out), "--title", "demo"]) == 0
    page = out.read_text(encoding="utf-8")
    assert "of 2 contracts" in page and "demo" in page
    assert "of 2 contracts" in capsys.readouterr().out


def test_cli_drift_csv_and_redact(tmp_path):  # html-report#5.1
    s, t = _dirs(tmp_path)
    csv = tmp_path / "d.csv"
    csv.write_text("commit_hash,commit_date,ghost_count,expired_count\n"
                   "aaa,2026-11-01T00:00:00+09:00,1,0\nbbb,2026-12-01T00:00:00+09:00,1,0\n")
    out = tmp_path / "r.html"
    assert report_main([str(s), str(t), "--out", str(out), "--drift-csv", str(csv), "--redact"]) == 0
    page = out.read_text(encoding="utf-8")
    assert "Drift curve" in page and "SPEC-" not in page


def test_cli_missing_dir_exit2(tmp_path, capsys):  # html-report#5.2
    out = tmp_path / "r.html"
    assert report_main([str(tmp_path / "nope"), str(tmp_path), "--out", str(out)]) == 2
    assert not out.exists()
    assert capsys.readouterr().err


# Req 6 — architecture
def test_html_report_is_pure():  # html-report#6.1
    src = (pathlib.Path(__file__).parent.parent / "revenant" / "application" / "html_report.py").read_text()
    assert not re.search(r"^\s*(import|from)\s+(os|subprocess|pathlib|io|socket|shutil|urllib)\b", src, re.M)
    assert "revenant.adapters" not in src and "..adapters" not in src


def test_median_matches_cli_text_report():  # html-report#1.2 (same figure as `revenant` text output)
    from revenant.application.report import render
    rep = AuditReport(total=3, verified_names=["a", "b"], expired_names=["a", "b"], expired_gaps_days=[6.5, 6.6])
    cli_med = [l for l in render(rep).splitlines() if "Median expiry gap" in l][0].split(": ")[1]
    assert "Median expiry gap (days)</span><b>%s</b>" % cli_med in hr.render_html(rep, title="t")


def test_drift_section_states_its_time_basis():  # html-report#4.1
    rows = hr.parse_drift_csv("commit_hash,commit_date,ghost_count,expired_count\n"
                              "aaa,2026-11-01T00:00:00+09:00,3,1\nbbb,2026-12-01T00:00:00+09:00,5,2\n")
    page = hr.render_html(_rep(), title="t", drift_rows=rows)
    assert "Each point is an audit of the repository at one past commit (2 commits)" in page
    assert "last point, now, is the current working tree" in page


def test_saved_report_says_how_to_rerun():  # html-report#5.1 (saved page + one-line rerun in closing block)
    page = hr.render_html(_rep(), title="t")
    top = page[:page.index('<div class="tiles">')]
    assert "This is a saved report." in top
    foot = page[page.index("<footer"):]
    assert "python3 -m revenant report" in foot


def test_tool_name_and_what_it_measures_above_headline():  # html-report#1.1 (UX review r1 #2)
    page = hr.render_html(_rep(), title="t")
    pre = page[page.index("<main>"):page.index("<h1")]
    assert "Contract Revenant" in pre
    assert "spec" in pre.lower() and "test" in pre.lower()


def test_no_negative_margins():  # UX review r1 blocker
    assert not re.search(r"margin:[^;}]*-\d", hr.render_html(_rep(), title="t"))


def test_trusted_tile_not_verified_label():  # UX review r1: Verified 175 included expired
    page = hr.render_html(_rep(), title="t")
    assert "Trusted</span><b>1</b>" in page
    assert ">Verified<" not in page


def test_ghost_naming_consistent():  # UX review r1: Ghost citations vs Ghost contracts
    page = hr.render_html(_rep(), title="t")
    assert "Ghost citations" not in page
    assert "Ghost contracts" in page


def test_expired_colour_is_not_blue():  # UX review r1: blue reads as positive in Toss grammar
    page = hr.render_html(_rep(), title="t")
    assert "#3182f6" not in page and "#1b64da" not in page


def test_ghost_list_collapsed():  # principle 7: evidence folded
    page = hr.render_html(_rep(), title="t")
    sec = page[page.index("Ghost contracts (2)") - 200:]
    assert "<details" in sec and "<summary" in sec


def test_drift_curve_gets_current_point():  # html-report#4.3 (UX review r1 #1)
    rows = hr.parse_drift_csv("commit_hash,commit_date,ghost_count,expired_count\n"
                              "aaa,2026-11-01T00:00:00+09:00,3,1\nbbb,2026-11-15T00:00:00+09:00,4,1\n")
    svg = hr.drift_svg(rows, now=(2, 2))
    assert svg.count("<circle") == 6
    assert ">now<" in svg
    assert ">2<" in svg  # end value written on the line
