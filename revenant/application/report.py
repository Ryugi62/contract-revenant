"""감사 결과를 사람이 읽는 글로. 첫 줄이 곧 시연 첫 화면."""
from ..domain.audit import AuditReport


def render(rep: AuditReport) -> str:
    pct = lambda n, d: (100.0 * n / d) if d else 0.0
    med = rep.expired_gap_median_days
    lines = [
        "계약: %d" % rep.total,
        "유령 인용: %d (%.1f%%) — 어떤 시험도 부르지 않은 계약" % (rep.ghost_count, pct(rep.ghost_count, rep.total)),
        "검증됨: %d" % rep.verified_count,
        "만료: %d (검증됨의 %.1f%%) — 계약이 마지막 검증 시험보다 늦게 바뀜" % (rep.expired_count, pct(rep.expired_count, rep.verified_count)),
        "만료 간격 중앙값(일): %s" % ("-" if med is None else "%.1f" % med),
        "신뢰 못 할 계약: %d (%.1f%%)" % (rep.ghost_count + rep.expired_count, pct(rep.ghost_count + rep.expired_count, rep.total)),
    ]
    return "\n".join(lines)
