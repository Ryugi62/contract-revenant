# Implementation Plan: 표류 곡선 (drift-curve)

## Overview

8개 태스크로 구성된다. application 계층(CommitResult·렌더링) → 순수성 시험 → adapters(git_source) → CLI 명령 → 서브커맨드 등록 → 통합 시험 순으로 진행하며, 각 태스크는 실패하는 시험을 먼저 작성한 뒤 구현한다.

## Task Dependency Graph

```
1 (render_csv) → 2 (render_bar) → 3 (purity) → 4 (git_source) → 5 (CLI) → 6 (subcommand) → 7 (integration) → 8 (전체 통과)
```

```json
{
  "waves": [
    {"wave": 1, "tasks": ["1"]},
    {"wave": 2, "tasks": ["2"]},
    {"wave": 3, "tasks": ["3"]},
    {"wave": 4, "tasks": ["4"]},
    {"wave": 5, "tasks": ["5"]},
    {"wave": 6, "tasks": ["6"]},
    {"wave": 7, "tasks": ["7"]},
    {"wave": 8, "tasks": ["8"]}
  ]
}
```

## Tasks

- [ ] 1. CommitResult 데이터 클래스 및 render_csv() 작성
  - [ ] 1.1 `tests/test_drift_application.py` 에 `render_csv` 단위 시험 작성 (실패 확인)
    - 헤더 행 존재, 오래된 순 정렬, ISO 8601 날짜 형식 검증
  - [ ] 1.2 `revenant/application/drift.py` 생성: `CommitResult` 데이터 클래스 정의
  - [ ] 1.3 `render_csv(results: list[CommitResult]) -> str` 구현
    - `commit_hash,commit_date,ghost_count,expired_count` 헤더
    - epoch 오름차순 정렬
    - commit_date는 ISO 8601 (로컬 타임존 포함)
  - [ ] 1.4 1.1 시험 통과 확인

- [ ] 2. render_bar() 작성
  - [ ] 2.1 `tests/test_drift_application.py` 에 `render_bar` 단위 시험 추가 (실패 확인)
    - 첫 줄 범례 `▓=유령인용 ░=만료` 포함 검증
    - ▓ 문자 수·░ 문자 수 정규화 검증
    - ghost=0·expired=0 일 때 막대 없음 검증
  - [ ] 2.2 `render_bar(results: list[CommitResult], bar_width: int = 20) -> str` 구현
    - 최댓값 정규화, 최대 bar_width 칸
    - 형식: `<hash7> <YYYY-MM-DD> <ghost_bar><expired_bar> G:<n> E:<n>`
  - [ ] 2.3 2.1 시험 통과 확인

- [ ] 3. application 계층 순수성 시험 추가
  - [ ] 3.1 `tests/test_purity.py` 에 `drift.py` 모듈 순수성 검사 추가 (subprocess·pathlib·os·io·git import 0건)
  - [ ] 3.2 순수성 시험 통과 확인

- [ ] 4. git_source 어댑터 작성
  - [ ] 4.1 `tests/test_git_source.py` 에 `list_commits` 단위 시험 작성 (subprocess monkeypatch, 실패 확인)
    - 반환 타입 `list[tuple[str, float]]`, 최신순 정렬 검증
    - 커밋 수 N 제한 검증
  - [ ] 4.2 `revenant/adapters/git_source.py` 생성: `GitError` 예외 클래스 정의
  - [ ] 4.3 `list_commits(repo: Path, n: int) -> list[tuple[str, float]]` 구현
    - `git log --format="%H %ct" -n <n>` 실행
    - CalledProcessError → GitError 변환
  - [ ] 4.4 4.1 시험 통과 확인
  - [ ] 4.5 `tests/test_git_source.py` 에 `load_snapshot` 단위 시험 작성 (subprocess monkeypatch, 실패 확인)
    - SPEC-*.md 파일 목록 열거 검증
    - test_*.py 파일 목록 열거 검증
    - 파일 없는 커밋 → 빈 리스트 반환 검증
  - [ ] 4.6 `load_snapshot(repo, commit_hash, spec_subdir, test_subdir, loose) -> tuple[list[Contract], list[TestFile]]` 구현
    - `git show <hash>:<subdir>` 으로 트리 열거
    - 파일별 `git show <hash>:<path>` 로 내용 획득
    - 파일별 `git log --format="%ct" -1 <hash> -- <path>` 로 mtime 획득
  - [ ] 4.7 4.5 시험 통과 확인

- [ ] 5. drift-curve CLI 명령 작성
  - [ ] 5.1 `tests/test_drift_cli.py` 에 CLI 단위 시험 작성 (git_source monkeypatch, 실패 확인)
    - 기본 10 커밋 순회 검증
    - `--commits N` 옵션 검증
    - `--out` 없을 때 CSV가 stdout으로 나오는지 검증
    - specs/tests 경로 없을 때 exit 2 검증
    - GitError 발생 시 exit 1 검증
  - [ ] 5.2 `revenant/cli.py` 에 `drift_curve_main(argv=None) -> int` 함수 추가
    - argparse 인자: `specs`, `tests`, `--repo`, `--commits`, `--out`, `--loose`
    - 경로 존재 확인 → stderr + exit 2
    - `list_commits` → 커밋별 `load_snapshot` → `audit` → `CommitResult` 수집
    - `render_bar` → stderr 출력
    - `render_csv` → `--out` 파일 저장 또는 stdout
    - GitError → stderr + exit 1
  - [ ] 5.3 5.1 시험 통과 확인

- [ ] 6. drift-curve 서브커맨드 등록
  - [ ] 6.1 `revenant/__main__.py` 또는 `revenant/cli.py` 에서 `drift-curve` 서브커맨드를 `drift_curve_main` 에 연결
  - [ ] 6.2 `tests/test_drift_cli.py` 에 서브커맨드 라우팅 시험 추가 및 통과 확인

- [ ] 7. 통합 시험
  - [ ] 7.1 `tests/test_drift_integration.py` 작성: tmpdir에 실제 git 레포 초기화, SPEC 파일·시험 파일을 여러 커밋에 걸쳐 추가
  - [ ] 7.2 `drift_curve_main` 호출 후 CSV 행 수 = 커밋 수, ghost/expired 단조 변화 검증
  - [ ] 7.3 통합 시험 통과 확인

- [ ] 8. 전체 시험 스위트 통과 확인
  - [ ] 8.1 `pytest tests/` 실행, 모든 기존 시험 + 신규 시험 통과 확인
  - [ ] 8.2 `test_purity` 가 drift.py·git_source.py 모두 검사하는지 확인

## Notes

- 모든 태스크는 시험 먼저(test-first) 원칙을 따른다: 실패하는 시험을 작성하고 통과를 확인한 뒤 다음 태스크로 넘어간다.
- `domain/` 계층은 변경하지 않는다. 기존 `audit()`, `Contract`, `TestFile`을 그대로 재사용한다.
- subprocess를 사용하는 `git_source.py`는 `domain/`이 아닌 `adapters/`에 위치한다.
- `application/drift.py`는 순수 함수만 포함하므로 `test_purity` 검사 대상이다.
