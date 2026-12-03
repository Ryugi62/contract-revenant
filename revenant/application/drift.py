"""표류 곡선(drift-curve) application 계층 — 순수 함수만."""
import datetime
from dataclasses import dataclass
from typing import List


@dataclass
class CommitResult:
    commit_hash: str
    commit_epoch: float   # Unix epoch 초
    ghost_count: int
    expired_count: int


def render_csv(results: List[CommitResult]) -> str:
    """CommitResult 목록을 CSV 문자열로 반환. epoch 오름차순 정렬."""
    header = "commit_hash,commit_date,ghost_count,expired_count"
    sorted_results = sorted(results, key=lambda r: r.commit_epoch)
    rows = [header]
    for r in sorted_results:
        dt = datetime.datetime.fromtimestamp(r.commit_epoch, tz=datetime.timezone.utc).astimezone()
        date_str = dt.isoformat()
        rows.append(f"{r.commit_hash},{date_str},{r.ghost_count},{r.expired_count}")
    return "\n".join(rows)


def render_bar(results: List[CommitResult], bar_width: int = 20) -> str:
    """CommitResult 목록을 막대 차트 문자열로 반환. epoch 오름차순 정렬.

    출력 형식:
      첫 줄: 범례  ▓=유령인용 ░=만료
      이후 줄: <hash7> <YYYY-MM-DD> <ghost_bar><expired_bar> G:<n> E:<n>
    """
    if not results:
        return "▓=유령인용 ░=만료"

    sorted_results = sorted(results, key=lambda r: r.commit_epoch)

    max_ghost = max(r.ghost_count for r in sorted_results)
    max_expired = max(r.expired_count for r in sorted_results)

    def _scale(value: int, max_val: int) -> int:
        if max_val == 0:
            return 0
        return round(value * bar_width / max_val)

    lines = ["▓=유령인용 ░=만료"]
    for r in sorted_results:
        dt = datetime.datetime.fromtimestamp(r.commit_epoch, tz=datetime.timezone.utc).astimezone()
        date_str = dt.strftime("%Y-%m-%d")
        hash7 = r.commit_hash[:7]
        ghost_bar = "▓" * _scale(r.ghost_count, max_ghost)
        expired_bar = "░" * _scale(r.expired_count, max_expired)
        lines.append(f"{hash7} {date_str} {ghost_bar}{expired_bar} G:{r.ghost_count} E:{r.expired_count}")
    return "\n".join(lines)
