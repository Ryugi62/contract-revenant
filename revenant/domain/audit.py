"""감사 규칙: 유령 인용·검증됨·만료. 순수 함수."""
import re
from dataclasses import dataclass, field
from statistics import median
from typing import List, Optional, Sequence

from .model import Contract, TestFile

DAY = 86400.0


@dataclass
class AuditReport:
    total: int
    ghost_names: List[str] = field(default_factory=list)
    verified_names: List[str] = field(default_factory=list)
    expired_names: List[str] = field(default_factory=list)
    expired_gaps_days: List[float] = field(default_factory=list)

    @property
    def ghost_count(self) -> int:
        return len(self.ghost_names)

    @property
    def verified_count(self) -> int:
        return len(self.verified_names)

    @property
    def expired_count(self) -> int:
        return len(self.expired_names)

    @property
    def expired_gap_median_days(self) -> Optional[float]:
        return median(self.expired_gaps_days) if self.expired_gaps_days else None


def _cites(name: str, text: str, loose: bool) -> bool:
    if loose:
        return name in text
    return re.search(r"(?<![\w-])" + re.escape(name) + r"(?![\w-])", text) is not None


def audit(contracts: Sequence[Contract], tests: Sequence[TestFile], loose: bool = False) -> AuditReport:
    rep = AuditReport(total=len(contracts))
    for c in contracts:
        citing = [t for t in tests if _cites(c.name, t.text, loose)]
        if not citing:
            rep.ghost_names.append(c.name)
            continue
        rep.verified_names.append(c.name)
        last_verified = max(t.changed_at for t in citing)
        if c.changed_at > last_verified:
            rep.expired_names.append(c.name)
            rep.expired_gaps_days.append(round((c.changed_at - last_verified) / DAY, 1))
    return rep
