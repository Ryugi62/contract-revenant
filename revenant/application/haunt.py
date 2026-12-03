"""Haunted report rendering — pure functions only. No I/O."""
from dataclasses import dataclass
from typing import List

from .drift import CommitResult


@dataclass
class CriterionDetail:
    """Full details of a single acceptance criterion."""
    id: str                    # e.g., "haunted-report#3.2"
    feature: str               # e.g., "haunted-report"
    text: str                  # Full sentence, list marker stripped
    changed_at: float          # epoch seconds


@dataclass
class GhostEntry:
    """A ghost criterion for tombstone rendering."""
    detail: CriterionDetail


@dataclass
class ExpiredEntry:
    """An expired criterion with drift age."""
    detail: CriterionDetail
    gap_days: float            # whole days


@dataclass
class HauntData:
    """All structured data needed to render the haunted report."""
    total_criteria: int
    ghost_entries: List[GhostEntry]
    expired_entries: List[ExpiredEntry]
    test_count: int
    drift_data: List[CommitResult]


def html_escape(text: str) -> str:
    """Escape HTML special characters. & must be replaced first."""
    return (text
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;"))


def truncate_text(text: str, max_len: int = 90) -> str:
    """Truncate text to max_len, appending '…' if truncated."""
    if len(text) <= max_len:
        return text
    return text[:max_len] + "…"


def _render_css() -> str:
    """Return the inline CSS block."""
    return """
:root {
    --color-bg: #0d0f14;
    --color-surface: #1a1d26;
    --color-border: #2e3245;
    --color-text: #c8cdd8;
    --color-heading: #e8ecf4;
    --color-accent: #7c5cbf;
    --color-ghost: #9e6b4a;
    --color-expired: #5a8a6e;
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    background-color: var(--color-bg);
    color: var(--color-text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    line-height: 1.6;
    padding: 2rem;
}

header {
    margin-bottom: 2rem;
}

h1, h2, h3 {
    color: var(--color-heading);
}

h1 {
    font-size: 2rem;
    margin-bottom: 1rem;
}

h2 {
    font-size: 1.5rem;
    margin-top: 2rem;
    margin-bottom: 1rem;
}

h3 {
    font-size: 1.2rem;
    margin-top: 1rem;
    margin-bottom: 0.5rem;
}

section {
    background-color: var(--color-surface);
    border: 1px solid var(--color-border);
    border-radius: 4px;
    padding: 1.5rem;
    margin-bottom: 2rem;
}

.hero {
    border-left: 4px solid var(--color-accent);
}

.hero-line {
    font-size: 1.5rem;
    font-weight: bold;
    color: var(--color-heading);
    margin-bottom: 0.5rem;
}

.test-count {
    color: var(--color-text);
}

.graveyard ul, .candles ul {
    list-style: none;
}

.tombstone {
    background-color: var(--color-bg);
    border-left: 3px solid var(--color-ghost);
    padding: 0.75rem;
    margin-bottom: 0.5rem;
}

.criterion-id {
    font-weight: bold;
    color: var(--color-ghost);
    margin-right: 0.5rem;
}

.candles .criterion-id {
    color: var(--color-expired);
}

.candles li {
    background-color: var(--color-bg);
    border-left: 3px solid var(--color-expired);
    padding: 0.75rem;
    margin-bottom: 0.5rem;
}

.expiry-gap {
    float: right;
    font-weight: bold;
    color: var(--color-expired);
}

.exorcise-guide {
    border: 2px solid var(--color-accent);
    background-color: var(--color-surface);
}

.exorcise-guide h2 {
    color: var(--color-accent);
    margin-top: 0;
}

@media (prefers-reduced-motion: reduce) {
    * {
        animation: none !important;
        transition: none !important;
    }
}
"""


def _render_hero(data: HauntData) -> str:
    """Render the hero section."""
    g = len(data.ghost_entries)
    n = data.total_criteria
    pct = round(100 * g / n, 1) if n > 0 else 0.0
    return f"""
<section class="hero">
    <p class="hero-line">{g} of {n} acceptance criteria are ghosts ({pct}%)</p>
    <p class="test-count">{data.test_count} test files scanned</p>
</section>
"""


def _render_graveyard(data: HauntData) -> str:
    """Render the graveyard section."""
    if not data.ghost_entries:
        return """
<section class="graveyard">
    <h2>Graveyard</h2>
    <p>No ghosts — all criteria are cited by at least one test.</p>
</section>
"""
    
    # Group by feature
    by_feature = {}
    for ge in data.ghost_entries:
        f = ge.detail.feature
        if f not in by_feature:
            by_feature[f] = []
        by_feature[f].append(ge)
    
    # Sort features alphabetically, sort criteria within each feature
    parts = ['<section class="graveyard">', '<h2>Graveyard</h2>']
    for feature in sorted(by_feature.keys()):
        parts.append(f'<h3>{html_escape(feature)}</h3>')
        parts.append('<ul>')
        for ge in sorted(by_feature[feature], key=lambda x: x.detail.id):
            crit_id = html_escape(ge.detail.id)
            crit_text = html_escape(truncate_text(ge.detail.text))
            parts.append(f'<li class="tombstone">')
            parts.append(f'<span class="criterion-id">{crit_id}</span>')
            parts.append(f'<span class="criterion-text">{crit_text}</span>')
            parts.append('</li>')
        parts.append('</ul>')
    parts.append('</section>')
    return "\n".join(parts)


def _render_candles(data: HauntData) -> str:
    """Render the candles section."""
    if not data.expired_entries:
        return """
<section class="candles">
    <h2>Candles (Expired)</h2>
    <p>No expired criteria.</p>
</section>
"""
    
    # Sort by gap_days descending
    sorted_expired = sorted(data.expired_entries, key=lambda x: x.gap_days, reverse=True)
    
    parts = ['<section class="candles">', '<h2>Candles (Expired)</h2>', '<ul>']
    for ee in sorted_expired:
        crit_id = html_escape(ee.detail.id)
        crit_text = html_escape(truncate_text(ee.detail.text))
        gap = int(ee.gap_days)
        parts.append('<li>')
        parts.append(f'<span class="criterion-id">{crit_id}</span>')
        parts.append(f'<span class="criterion-text">{crit_text}</span>')
        parts.append(f'<span class="expiry-gap">{gap} days</span>')
        parts.append('</li>')
    parts.append('</ul>')
    parts.append('</section>')
    return "\n".join(parts)


def _render_drift_svg(data: HauntData) -> str:
    """Render the inline SVG drift curve."""
    if not data.drift_data:
        # Empty chart: axes only
        return """
<svg viewBox="0 0 800 400" xmlns="http://www.w3.org/2000/svg">
    <rect width="800" height="400" fill="#1a1d26"/>
    <line x1="50" y1="350" x2="750" y2="350" stroke="#2e3245" stroke-width="2"/>
    <line x1="50" y1="50" x2="50" y2="350" stroke="#2e3245" stroke-width="2"/>
    <text x="400" y="380" fill="#c8cdd8" text-anchor="middle" font-size="14">Commits</text>
    <text x="20" y="200" fill="#c8cdd8" text-anchor="middle" font-size="14" transform="rotate(-90 20 200)">Count</text>
</svg>
"""
    
    # Sort data by epoch
    sorted_data = sorted(data.drift_data, key=lambda r: r.commit_epoch)
    
    # Compute chart bounds
    n = len(sorted_data)
    max_ghost = max(r.ghost_count for r in sorted_data)
    max_expired = max(r.expired_count for r in sorted_data)
    max_count = max(max_ghost, max_expired, 1)
    
    # SVG dimensions
    chart_left = 50
    chart_right = 750
    chart_top = 50
    chart_bottom = 350
    chart_width = chart_right - chart_left
    chart_height = chart_bottom - chart_top
    
    # Compute polyline points
    def _scale_x(i):
        if n == 1:
            return chart_left + chart_width / 2
        return chart_left + (i / (n - 1)) * chart_width
    
    def _scale_y(count):
        return chart_bottom - (count / max_count) * chart_height
    
    ghost_points = " ".join(f"{_scale_x(i)},{_scale_y(r.ghost_count)}" for i, r in enumerate(sorted_data))
    expired_points = " ".join(f"{_scale_x(i)},{_scale_y(r.expired_count)}" for i, r in enumerate(sorted_data))
    
    return f"""
<svg viewBox="0 0 800 400" xmlns="http://www.w3.org/2000/svg">
    <rect width="800" height="400" fill="#1a1d26"/>
    <line x1="50" y1="350" x2="750" y2="350" stroke="#2e3245" stroke-width="2"/>
    <line x1="50" y1="50" x2="50" y2="350" stroke="#2e3245" stroke-width="2"/>
    <polyline points="{ghost_points}" fill="none" stroke="#9e6b4a" stroke-width="2"/>
    <polyline points="{expired_points}" fill="none" stroke="#5a8a6e" stroke-width="2"/>
    <text x="400" y="380" fill="#c8cdd8" text-anchor="middle" font-size="14">Commits</text>
    <text x="20" y="200" fill="#c8cdd8" text-anchor="middle" font-size="14" transform="rotate(-90 20 200)">Count</text>
    <circle cx="600" cy="30" r="5" fill="#9e6b4a"/>
    <text x="610" y="35" fill="#c8cdd8" font-size="12">Ghosts</text>
    <circle cx="680" cy="30" r="5" fill="#5a8a6e"/>
    <text x="690" y="35" fill="#c8cdd8" font-size="12">Expired</text>
</svg>
"""


def _render_exorcise_guide() -> str:
    """Render the exorcise guide section."""
    return """
<section class="exorcise-guide">
    <h2>How to Exorcise Ghosts</h2>
    <p>To fix ghost criteria, either:</p>
    <ol>
        <li>Write a focused test that checks the criterion and add these tags:
            <ul>
                <li><code># Feature: &lt;feature-name&gt;</code></li>
                <li><code># Validates: Requirements &lt;criterion-id&gt;</code></li>
            </ul>
        </li>
        <li>Add those tags to an existing test that already checks the criterion (never tag a test that doesn't verify it).</li>
        <li>Let Kiro do it: the <strong>Ghost guard</strong> hook runs after every spec task, or type <code>#exorcise</code> in Kiro chat to exorcise on demand.</li>
    </ol>
    <p>After tagging, rerun <code>python3 -m revenant kiro .</code> to verify the ghosts are gone.</p>
</section>
"""


def render_haunt_report(data: HauntData) -> str:
    """Render a self-contained HTML audit report from structured data.
    
    Pure function: no I/O, no subprocess, no network.
    """
    parts = [
        '<!DOCTYPE html>',
        '<html lang="en">',
        '<head>',
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
        '<title>Contract Revenant Haunted Report</title>',
        '<style>',
        _render_css(),
        '</style>',
        '</head>',
        '<body>',
        '<header>',
        '<h1>Contract Revenant Audit</h1>',
        '</header>',
        '<main>',
        _render_hero(data),
        _render_graveyard(data),
        _render_candles(data),
        '<section class="drift-curve">',
        '<h2>Drift Curve</h2>',
        _render_drift_svg(data),
        '</section>',
        _render_exorcise_guide(),
        '</main>',
        '</body>',
        '</html>',
    ]
    return "\n".join(parts)
