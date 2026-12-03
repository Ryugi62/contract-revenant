# Design Document

## Overview

drift-curve는 git 커밋 시계열에 걸쳐 계약 감사를 반복 실행하고, 결과를 CSV와 터미널 막대로 표시한다. Contract Revenant의 기존 Clean Architecture 계층 구조를 그대로 따르며, git I/O를 담당하는 새 어댑터와 표류 집계·렌더링 로직만 추가한다.

## Architecture

```
cli.py (drift_curve_main)
  └─ adapters/git_source.py    ← git 커밋 목록 조회, git show로 파일 내용 읽기
       └─ domain/audit.py      ← 기존 audit() 그대로 호출 (변경 없음)
  └─ application/drift.py      ← CommitResult 집계, CSV·막대 렌더링
```

역방향 import 금지: domain은 application·adapters·cli를 모른다.

## Components and Interfaces

### domain/ (변경 없음)

기존 `Contract`, `TestFile`, `audit()`, `AuditReport`를 그대로 사용한다. drift-curve 전용 도메인 타입은 추가하지 않는다.

### adapters/git_source.py (신규)

**책임**: subprocess를 사용해 git 명령을 실행하고, 각 커밋 시점의 계약·시험 데이터를 domain 객체로 변환해 반환한다.

**주요 함수**:

```
list_commits(repo: Path, n: int) -> list[tuple[str, float]]
```
- `git log --format="%H %ct" -n <n>` 로 커밋 해시와 epoch 시각 목록을 최신순으로 반환.

```
load_snapshot(repo: Path, commit_hash: str,
              spec_subdir: str, test_subdir: str,
              loose: bool = False) -> tuple[list[Contract], list[TestFile]]
```
- `git show <hash>:<spec_subdir>` 으로 트리 항목을 열거해 SPEC-*.md 파일 목록을 얻는다.
- 각 파일에 대해 `git show <hash>:<path>` 로 내용을 읽고, `git log --format="%ct" -1 <hash> -- <path>` 로 해당 커밋 직전까지의 마지막 수정 시각을 얻는다.
- test_*.py 파일도 동일한 방식으로 처리한다.
- 작업 디렉터리 체크아웃 없음.

**오류 처리**: subprocess.CalledProcessError 발생 시 `GitError`(신규 예외 클래스)를 던진다.

### application/drift.py (신규)

**책임**: 순수 함수로 커밋 결과 목록을 받아 CSV 문자열과 터미널 막대 문자열을 생성한다. subprocess·pathlib·os를 import하지 않는다.

**데이터 클래스**:

```python
@dataclass(frozen=True)
class CommitResult:
    commit_hash: str    # 40자 full hash
    commit_epoch: float # 커밋 시각 (epoch초)
    ghost_count: int
    expired_count: int
```

**주요 함수**:

```
render_csv(results: list[CommitResult]) -> str
```
- 헤더: `commit_hash,commit_date,ghost_count,expired_count`
- 행: 오래된 순(epoch 오름차순) 정렬
- commit_date: `datetime.fromtimestamp(epoch, tz=timezone.utc).astimezone().isoformat()`

```
render_bar(results: list[CommitResult], bar_width: int = 20) -> str
```
- 첫 줄: `▓=유령인용 ░=만료`
- 이후 각 줄: `<hash7> <YYYY-MM-DD> <ghost_bar><expired_bar> G:<n> E:<n>`
- 정규화: `max(ghost_count, expired_count)` 가 bar_width에 대응; 모두 0이면 막대 없음
- 오래된 순 출력

### cli.py 확장

`drift_curve_main(argv=None) -> int` 함수를 추가한다. 기존 `main()` 함수는 변경하지 않는다.

**인자**:
```
specs               SPEC-*.md가 있는 폴더 (위치 인자)
tests               test_*.py가 있는 폴더 (위치 인자)
--repo REPO         git 레포 루트 (기본: specs 경로)
--commits N         커밋 수 (기본: 10)
--out PATH          CSV 저장 경로 (없으면 stdout)
--loose             인용을 단순 부분 문자열로 판정
```

**흐름**:
1. specs, tests 경로 존재 확인 → 없으면 stderr + exit 2
2. `list_commits(repo, n)` → 커밋 목록
3. 각 커밋에 대해 `load_snapshot()` → `audit()` → `CommitResult` 수집
4. `render_bar()` → stderr 출력
5. `render_csv()` → `--out` 파일 저장 또는 stdout 출력
6. GitError 발생 시 stderr + exit 1

**서브커맨드 등록**: `__main__.py` 또는 `cli.py` 의 `main()` 에서 `drift-curve` 서브커맨드를 `drift_curve_main` 에 연결한다.

## Data Flow

```
git log → list[( hash, epoch )]
  ↓ (각 커밋)
git show (트리) → 파일 경로 목록
  ↓
git show (파일 내용) + git log (파일 mtime) → Contract[], TestFile[]
  ↓
audit(contracts, tests) → AuditReport
  ↓
CommitResult(hash, epoch, ghost_count, expired_count)
  ↓
render_csv() → CSV 문자열   →  파일 / stdout
render_bar() → 막대 문자열  →  stderr
```

## Data Models

### CommitResult (application/drift.py)

```python
@dataclass(frozen=True)
class CommitResult:
    commit_hash: str    # 40자 full SHA-1 해시
    commit_epoch: float # 커밋 시각 (Unix epoch초)
    ghost_count: int    # 해당 커밋 시점의 유령 인용 건수
    expired_count: int  # 해당 커밋 시점의 만료 건수
```

### list_commits 반환 타입

`list[tuple[str, float]]` — (full_hash, commit_epoch) 쌍의 목록, 최신순.

### load_snapshot 반환 타입

`tuple[list[Contract], list[TestFile]]` — 기존 domain 모델을 그대로 사용.

## Key Design Decisions

| 결정 | 이유 |
|------|------|
| git show로만 읽기, 체크아웃 없음 | 작업 디렉터리 오염 방지, 병렬 실행 안전 |
| 파일 mtime 대신 `git log -1 <hash> -- <path>` | 체크아웃하지 않으므로 mtime 사용 불가 |
| CommitResult를 application 계층에 | 도메인은 시계열 개념을 모름; 집계는 application 책임 |
| stderr에 막대, stdout에 CSV | 파이프(`\| head`, `> file.csv`) 친화적 |
| bar_width 최대 20, 최댓값 정규화 | 넓은 차이가 있어도 한 줄에 수용 가능 |

## Error Handling

| 오류 상황 | 처리 방식 |
|-----------|-----------|
| specs 또는 tests 경로 없음 | stderr 메시지 + exit 2 |
| git 명령 실패 (CalledProcessError) | `GitError` 예외로 감싸서 cli에서 stderr + exit 1 |
| 커밋에 해당 파일 없음 | ghost=0, expired=0 으로 기록하고 계속 진행 |
| `--commits` 에 레포 커밋 수보다 큰 값 | 존재하는 커밋까지만 처리, 오류 없음 |

## Testing Strategy

- 시험 먼저(test-first) 원칙: 각 태스크는 실패하는 시험을 먼저 작성한 뒤 구현한다.
- `adapters/git_source.py`: subprocess를 monkeypatch하여 단위 시험; 실제 git 없이 동작 확인.
- `application/drift.py`: 순수 함수이므로 입력/출력만으로 단위 시험.
- `test_purity.py` 확장: `drift.py` 도 os·subprocess·pathlib import 0건 검사.
- 통합 시험: tmpdir에 실제 git 레포를 초기화해 CLI end-to-end 흐름 확인.
