"""Audit result as plain text. The first line is the first thing a user sees."""
from ..domain.audit import AuditReport


def render(rep: AuditReport) -> str:
    pct = lambda n, d: (100.0 * n / d) if d else 0.0
    med = rep.expired_gap_median_days
    lines = [
        "Contracts: %d" % rep.total,
        "Ghost citations: %d (%.1f%%) — no test cites the contract" % (rep.ghost_count, pct(rep.ghost_count, rep.total)),
        "Verified: %d" % rep.verified_count,
        "Expired: %d (%.1f%% of verified) — the contract changed after its last citing test" % (rep.expired_count, pct(rep.expired_count, rep.verified_count)),
        "Median expiry gap (days): %s" % ("-" if med is None else "%.1f" % med),
        "Cannot be trusted: %d (%.1f%%)" % (rep.ghost_count + rep.expired_count, pct(rep.ghost_count + rep.expired_count, rep.total)),
    ]
    return "\n".join(lines)
