# 설계
- `domain/model.py` Contract·TestFile / `domain/audit.py` audit() → AuditReport (순수).
- `application/report.py` 한국어 요약. `adapters/fs_source.py` 폴더·git 마지막 커밋 시각 읽기. `cli.py` 인자 처리.
- 결정: 시각은 파일 mtime(기본) 또는 `--git REPO`의 마지막 커밋 시각 — 체크아웃은 mtime을 덮어쓰므로 실제 감사는 git 시각을 쓴다.
- 검증: tests/ 15개, 볼트 실측 입력 대조(유령 41·만료 18).
