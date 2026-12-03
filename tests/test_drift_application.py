"""drift application 계층 단위 시험."""
import datetime
import pytest

from revenant.application.drift import CommitResult, render_csv


# ── render_csv ───────────────────────────────────────────────────────────────

def _make_results():
    return [
        CommitResult(commit_hash="aabbccdd1234567", commit_epoch=2000.0, ghost_count=3, expired_count=1),
        CommitResult(commit_hash="ff00112233445566", commit_epoch=1000.0, ghost_count=5, expired_count=2),
    ]


def test_render_csv_has_header():
    csv = render_csv(_make_results())
    first_line = csv.splitlines()[0]
    assert first_line == "commit_hash,commit_date,ghost_count,expired_count"


def test_render_csv_sorted_by_epoch_ascending():
    csv = render_csv(_make_results())
    lines = csv.splitlines()
    # epoch 1000 이 먼저, 2000 이 나중
    assert "ff001122" in lines[1]
    assert "aabbccdd" in lines[2]


def test_render_csv_iso8601_date():
    csv = render_csv(_make_results())
    lines = csv.splitlines()
    # epoch 1000 → 1970-01-01T00:16:40 (UTC) 형태. 타임존 오프셋 포함 여부 확인
    # 최소한 'T' 구분자와 날짜 패턴이 있어야 함
    for line in lines[1:]:
        parts = line.split(",")
        date_str = parts[1]
        # ISO 8601: YYYY-MM-DDTHH:MM:SS 형태 (뒤에 타임존 오프셋이나 +00:00 등 포함)
        assert "T" in date_str or " " not in date_str, f"ISO 8601 형식 아님: {date_str!r}"
        assert len(date_str) >= 19  # 최소 YYYY-MM-DDTHH:MM:SS


def test_render_csv_empty():
    csv = render_csv([])
    assert csv.strip() == "commit_hash,commit_date,ghost_count,expired_count"


# ── render_bar ───────────────────────────────────────────────────────────────

from revenant.application.drift import render_bar


def _bar_results():
    return [
        CommitResult(commit_hash="aabbccdd1234567", commit_epoch=1000.0, ghost_count=10, expired_count=5),
        CommitResult(commit_hash="ff001122334455aa", commit_epoch=2000.0, ghost_count=0,  expired_count=0),
        CommitResult(commit_hash="1234567890abcdef", commit_epoch=3000.0, ghost_count=5,  expired_count=10),
    ]


def test_render_bar_first_line_legend():
    bar = render_bar(_bar_results())
    first_line = bar.splitlines()[0]
    assert "▓" in first_line and "░" in first_line
    assert "유령인용" in first_line or "ghost" in first_line.lower() or "유령" in first_line
    assert "만료" in first_line or "expired" in first_line.lower()


def test_render_bar_zero_ghost_zero_expired_no_chars():
    bar = render_bar(_bar_results())
    lines = bar.splitlines()
    # ff001122334455aa 의 앞 7자 = "ff00112"
    zero_line = next(l for l in lines if l.startswith("ff00112"))
    assert "▓" not in zero_line
    assert "░" not in zero_line


def test_render_bar_normalized_width():
    results = _bar_results()
    bar = render_bar(results, bar_width=20)
    lines = bar.splitlines()
    data_lines = [l for l in lines if l.startswith(("aabb", "ff00", "1234"))]
    for line in data_lines:
        ghost_chars = line.count("▓")
        expired_chars = line.count("░")
        assert ghost_chars <= 20
        assert expired_chars <= 20


def test_render_bar_max_bar_reaches_full_width():
    results = [
        CommitResult(commit_hash="aaaa000000000000", commit_epoch=1000.0, ghost_count=20, expired_count=0),
        CommitResult(commit_hash="bbbb000000000000", commit_epoch=2000.0, ghost_count=10, expired_count=0),
    ]
    bar = render_bar(results, bar_width=20)
    lines = bar.splitlines()
    max_line = next(l for l in lines if l.startswith("aaaa"))
    assert max_line.count("▓") == 20


def test_render_bar_line_format():
    bar = render_bar(_bar_results())
    lines = bar.splitlines()
    data_lines = [l for l in lines if not l.startswith("▓") and l.strip()]
    for line in data_lines:
        # 형식: <hash7> <YYYY-MM-DD> <bars> G:<n> E:<n>
        assert "G:" in line and "E:" in line


def test_render_bar_empty():
    bar = render_bar([])
    # 빈 경우 범례 행만 있거나 빈 문자열
    assert "▓" in bar or bar.strip() == ""
