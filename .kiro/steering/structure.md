---
inclusion: always
---
# 구조 규칙 (Clean Architecture)
- `revenant/domain/` 순수 — os·subprocess·pathlib·네트워크 import 금지 (tests/test_purity.py가 집행).
- `revenant/application/` 도메인만 안다. `revenant/adapters/` 파일·git I/O. `revenant/cli.py` 진입점.
- 의존 방향은 domain ← application ← adapters ← cli, 역방향 금지.
- 새 규칙은 실패하는 시험부터(tests/), 그다음 최소 구현. 시험 없는 코드는 커밋하지 않는다.
