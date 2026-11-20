"""도메인 모델 — 계약(SPEC)과 시험. I/O를 모른다."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Contract:
    name: str          # 예: SPEC-incident-audit
    changed_at: float  # 마지막 수정 시각(epoch초)


@dataclass(frozen=True)
class TestFile:
    __test__ = False   # pytest가 시험 클래스로 오해하지 않게
    name: str
    text: str
    changed_at: float
