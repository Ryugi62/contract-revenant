"""html-report — one self-contained HTML page per audit. Pure functions only (.kiro/specs/html-report)."""
from html import escape
from typing import List, Optional, Sequence, Tuple

from ..domain.audit import AuditReport
from .drift import CommitResult

DEFINITIONS = {
    "Contracts": "Spec files (requirements) found in the specs folder.",
    "Ghost citations": "Contracts that no test cites. Nothing backs the claim that they are verified.",
    "Verified": "Contracts cited by at least one test.",
    "Expired": "Verified contracts that changed after the latest test that cites them.",
    "Median expiry gap (days)": "How long, at the median, an expired contract has been ahead of its tests.",
}


def untrusted(rep: AuditReport) -> Tuple[int, int, float]:
    n = rep.ghost_count + rep.expired_count
    pct = (100.0 * n / rep.total) if rep.total else 0.0
    return n, rep.total, pct


def headline(rep: AuditReport) -> str:
    n, total, pct = untrusted(rep)
    return "%d of %d contracts (%.1f%%) can no longer be trusted" % (n, total, pct)


def redact(rep: AuditReport) -> AuditReport:
    names = sorted(set(rep.ghost_names) | set(rep.verified_names) | set(rep.expired_names))
    alias = {nm: "contract-%03d" % (i + 1) for i, nm in enumerate(names)}
    return AuditReport(
        total=rep.total,
        ghost_names=[alias[n] for n in rep.ghost_names],
        verified_names=[alias[n] for n in rep.verified_names],
        expired_names=[alias[n] for n in rep.expired_names],
        expired_gaps_days=list(rep.expired_gaps_days),
    )


def parse_drift_csv(text: str) -> List[CommitResult]:
    """CSV text from `revenant drift-curve` → rows in file order. Dates are kept as text in commit_hash label."""
    rows: List[CommitResult] = []
    for line in text.strip().splitlines()[1:]:
        parts = line.strip().split(",")
        if len(parts) != 4:
            continue
        h, date, g, e = parts
        r = CommitResult(commit_hash=h, commit_epoch=0.0, ghost_count=int(g), expired_count=int(e))
        r.commit_date = date[:10]  # type: ignore[attr-defined]
        rows.append(r)
    return rows


def drift_svg(rows: Sequence[CommitResult]) -> str:
    W, H, L, R, T, B = 640, 220, 44, 16, 16, 36
    top = max([max(r.ghost_count, r.expired_count) for r in rows] + [1])
    n = len(rows)

    def x(i):
        return L + (W - L - R) * (i / (n - 1) if n > 1 else 0.5)

    def y(v):
        return T + (H - T - B) * (1 - v / top)

    def series(attr, cls):
        pts = [(x(i), y(getattr(r, attr))) for i, r in enumerate(rows)]
        line = '<polyline class="%s" points="%s"/>' % (cls, " ".join("%.1f,%.1f" % p for p in pts))
        dots = "".join('<circle class="%s" cx="%.1f" cy="%.1f" r="3"/>' % (cls, px, py) for px, py in pts)
        return line + dots

    first = escape(getattr(rows[0], "commit_date", rows[0].commit_hash[:7]))
    last = escape(getattr(rows[-1], "commit_date", rows[-1].commit_hash[:7]))
    return (
        '<svg viewBox="0 0 %d %d" role="img" '
        'aria-label="Ghost citations and expired contracts per commit">' % (W, H)
        + '<line class="axis" x1="%d" y1="%.1f" x2="%d" y2="%.1f"/>' % (L, y(0), W - R, y(0))
        + '<text x="%d" y="%.1f" class="lbl" text-anchor="end">%d</text>' % (L - 6, y(top) + 4, top)
        + '<text x="%d" y="%.1f" class="lbl" text-anchor="end">0</text>' % (L - 6, y(0) + 4)
        + series("ghost_count", "ghost") + series("expired_count", "expired")
        + '<text x="%.1f" y="%d" class="lbl" text-anchor="start">%s</text>' % (x(0), H - 10, first)
        + '<text x="%.1f" y="%d" class="lbl" text-anchor="end">%s</text>' % (x(n - 1), H - 10, last)
        + "</svg>"
    )


CSS = """
:root{--fg:#191f28;--sub:#4e5968;--line:#e5e8eb;--bg:#f9fafb;--accent:#f04452;--accent-text:#d91a2a;--blue:#3182f6}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
main{max-width:880px;margin:0 auto;padding:48px 20px 64px}
h1.headline{font-size:32px;line-height:1.3;margin:0 0 8px;font-weight:700}
.sub{color:var(--sub);margin:0 0 32px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:40px}
.tile{background:#fff;border:1px solid var(--line);border-radius:16px;padding:16px}
.tile b{display:block;font-size:28px;line-height:1.2}.tile span{font-weight:600}
.tile p{margin:6px 0 0;color:var(--sub);font-size:13px;line-height:1.45}
.tile.warn.red b{color:var(--accent-text)}.tile.warn.blue b{color:#1b64da}
section{background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px 24px;margin-bottom:16px}
h2{font-size:20px;margin:0 0 12px}table{width:100%;border-collapse:collapse}
td,th{text-align:left;padding:8px 0;border-bottom:1px solid var(--line)}th{color:var(--sub);font-weight:600}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
ul.names{columns:2;margin:0;padding-left:20px}code{font-size:14px}
svg{width:100%;height:auto}.axis{stroke:var(--line)}.lbl{fill:var(--sub);font-size:12px}
polyline{fill:none;stroke-width:2}polyline.ghost{stroke:var(--accent)}polyline.expired{stroke:var(--blue);stroke-dasharray:6 4}
circle.ghost{fill:var(--accent)}circle.expired{fill:var(--blue)}
.legend span{margin-right:16px;color:var(--sub)}.legend i{display:inline-block;width:12px;height:12px;border-radius:6px;margin-right:6px;vertical-align:-1px}
.note{color:var(--sub);font-size:13px;margin:8px 0 0}
.note.lead{margin:-20px 0 32px}
.statebar{margin:0 0 32px}.bar{display:flex;height:16px;border-radius:8px;overflow:hidden;background:var(--line)}
.seg.trusted,i.trusted{background:#03b26c}.seg.expired,i.expired{background:var(--blue)}.seg.ghost,i.ghost{background:var(--accent)}
.keys{margin:8px 0 0;color:var(--sub);font-size:14px}.keys .key{margin-right:20px;white-space:nowrap}
.keys i{display:inline-block;width:10px;height:10px;border-radius:5px;margin-right:6px}
footer{color:var(--sub);font-size:13px;margin-top:32px}
"""


def state_bar(rep: AuditReport) -> str:
    """Trusted / Expired / Ghost in one bar (Req 1.4). Empty string when there are no contracts."""
    if not rep.total:
        return ""
    trusted = rep.verified_count - rep.expired_count
    parts = [("trusted", "Trusted", trusted), ("expired", "Expired", rep.expired_count), ("ghost", "Ghost", rep.ghost_count)]
    segs = "".join('<span class="seg %s" style="width:%.1f%%"></span>' % (k, 100.0 * n / rep.total) for k, _, n in parts)
    labels = "".join('<span class="key"><i class="%s"></i>%s %d (%.1f%%)</span>' % (k, lbl, n, 100.0 * n / rep.total)
                     for k, lbl, n in parts)
    return ('<div class="statebar" role="img" aria-label="Trusted, expired and ghost contracts">'
            '<div class="bar">%s</div><p class="keys">%s</p></div>' % (segs, labels))


def _tile(label: str, value: str, warn: bool = False, tone: str = "red") -> str:
    return '<div class="tile%s"><span>%s</span><b>%s</b><p>%s</p></div>' % (
        (" warn " + tone) if warn else "", escape(label), escape(value), escape(DEFINITIONS[label]))


def render_html(rep: AuditReport, title: str, drift_rows: Optional[Sequence[CommitResult]] = None,
                generated_at: str = "") -> str:
    n, total, pct = untrusted(rep)
    med = rep.expired_gap_median_days
    head = '<h1 class="headline">%s</h1>' % escape(headline(rep))
    if total == 0:
        sub = "No contracts were found in the specs folder."
    else:
        sub = "%d never cited by any test, %d changed after their last citing test." % (rep.ghost_count, rep.expired_count)
    tiles = "".join([
        _tile("Contracts", str(rep.total)),
        _tile("Ghost citations", str(rep.ghost_count), warn=rep.ghost_count > 0),
        _tile("Verified", str(rep.verified_count)),
        _tile("Expired", str(rep.expired_count), warn=rep.expired_count > 0, tone="blue"),
        _tile("Median expiry gap (days)", "-" if med is None else "%.1f" % med),
    ])
    pairs = sorted(zip(rep.expired_names, rep.expired_gaps_days), key=lambda p: (-p[1], p[0]))
    if pairs:
        expired = ('<table><tr><th>Contract</th><th class="num">Gap (days)</th></tr>'
                   + "".join('<tr><td><code>%s</code></td><td class="num">%.1f</td></tr>' % (escape(nm), g)
                             for nm, g in pairs) + "</table>")
    else:
        expired = "<p>None.</p>"
    ghosts = sorted(rep.ghost_names)
    ghost_html = ('<ul class="names">' + "".join("<li><code>%s</code></li>" % escape(g) for g in ghosts) + "</ul>"
                  if ghosts else "<p>None.</p>")
    drift = ""
    if drift_rows:
        drift = ('<section><h2>Drift curve</h2><p class="legend"><span><i style="background:#f04452"></i>Ghost citations</span>'
                 '<span><i style="background:#3182f6"></i>Expired</span></p>%s<p class="note">Each point is an audit of the '
                 'repository at one past commit (%d commits). The figures above are the current working tree, '
                 'so the last point can differ from them.</p></section>' % (drift_svg(drift_rows), len(drift_rows)))
    foot = "Generated by Contract Revenant%s. A contract is cited when its name appears in a test with word boundaries." % (
        " on " + escape(generated_at) if generated_at else "")
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>%s</title><style>%s</style></head><body><main>%s<p class=\"sub\">%s</p>"
        '<p class="note lead">This is a saved report. Run it on your own repo: '
        '<code>python3 -m revenant report SPECS TESTS --out report.html</code></p>'

        '%s<div class="tiles">%s</div>%s'
        "<section><h2>Expired contracts</h2>%s</section>"
        "<section><h2>Ghost contracts</h2>%s</section>"
        "<footer>%s · %s</footer></main></body></html>"
    ) % (escape(title), CSS, head, escape(sub), state_bar(rep), tiles, drift, expired, ghost_html, escape(title), foot)
