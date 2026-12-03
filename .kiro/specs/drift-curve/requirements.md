# Requirements Document

## Introduction

표류 곡선(drift-curve) 기능은 git 레포지토리의 커밋 여러 시점마다 계약 감사를 반복 실행해, 유령 인용(GhostCitation) 건수와 만료(Expired) 건수의 추이를 CSV 파일과 터미널 한 줄 막대로 보여 준다. Contract Revenant의 기존 `audit()` 도메인 로직을 재사용하며, git I/O는 adapters 계층에만 둔다.

## Requirements

### 1. 커밋 순회

1.1 WHEN 사용자가 `revenant drift-curve specs tests --repo <경로>` 를 실행하면 THE SYSTEM SHALL 해당 git 레포지토리의 최신 커밋부터 순서대로 최대 N개(기본 10) 커밋을 대상으로 감사를 수행한다.

1.2 WHEN `--commits N` 옵션이 주어지면 THE SYSTEM SHALL 최신 커밋부터 N개 커밋을 대상으로 한다.

1.3 WHEN 레포지토리의 전체 커밋 수가 N보다 적으면 THE SYSTEM SHALL 존재하는 모든 커밋을 대상으로 하고 오류 없이 실행된다.

1.4 WHEN 커밋마다 계약·시험 파일을 읽을 때 THE SYSTEM SHALL `git show <hash>:<path>` 로 파일 내용을 조회하여 작업 디렉터리를 체크아웃하지 않는다.

1.5 WHEN 특정 커밋에 계약 파일 또는 시험 파일이 하나도 없으면 THE SYSTEM SHALL 해당 커밋의 ghost_count와 expired_count를 0으로 기록하고 계속 진행한다.

### 2. 도메인 감사 재사용

2.1 WHEN 각 커밋의 파일 목록과 내용이 준비되면 THE SYSTEM SHALL 기존 `audit()` 함수를 그대로 호출하여 ghost_count와 expired_count를 구한다.

2.2 THE SYSTEM SHALL 도메인 계층(domain/)에 git·파일시스템·subprocess 관련 코드를 추가하지 않는다.

### 3. CSV 출력

3.1 WHEN 감사가 완료되면 THE SYSTEM SHALL `commit_hash,commit_date,ghost_count,expired_count` 헤더를 가진 CSV를 생성한다.

3.2 WHEN `--out <경로>` 옵션이 주어지면 THE SYSTEM SHALL 해당 경로에 CSV 파일을 저장한다.

3.3 WHEN `--out` 옵션이 없으면 THE SYSTEM SHALL CSV를 표준 출력으로 내보낸다.

3.4 WHEN CSV를 작성할 때 THE SYSTEM SHALL 커밋을 오래된 순(오름차순)으로 행을 정렬한다.

3.5 WHEN commit_date를 기록할 때 THE SYSTEM SHALL ISO 8601 형식(예: `2024-03-15T09:00:00+09:00`)으로 기록한다.

### 4. 터미널 막대 출력

4.1 WHEN 감사가 완료되면 THE SYSTEM SHALL 커밋별로 한 줄의 막대를 터미널(stderr)에 출력한다.

4.2 THE SYSTEM SHALL 각 줄을 `<short_hash> <date> <ghost_bar><expired_bar> G:<ghost_count> E:<expired_count>` 형식으로 출력한다.

4.3 THE SYSTEM SHALL ghost 막대를 `▓` 문자, expired 막대를 `░` 문자로 표시한다.

4.4 WHEN 막대 너비를 계산할 때 THE SYSTEM SHALL 해당 실행의 ghost_count·expired_count 최댓값을 기준으로 정규화하여 최대 20칸을 사용한다.

4.5 WHEN ghost_count와 expired_count가 모두 0이면 THE SYSTEM SHALL 막대를 비워 두고 `G:0 E:0`을 출력한다.

4.6 THE SYSTEM SHALL 터미널 막대 출력의 첫 줄에 범례(`▓=유령인용 ░=만료`)를 표시한다.

### 5. CLI 인터페이스

5.1 WHEN 사용자가 `revenant drift-curve specs tests` 를 실행하면 THE SYSTEM SHALL `specs`를 SPEC-*.md 파일이 있는 폴더로, `tests`를 test_*.py 파일이 있는 폴더로 사용한다.

5.2 WHEN `--repo <경로>` 옵션이 주어지면 THE SYSTEM SHALL 해당 경로를 git 레포지토리 루트로 사용한다.

5.3 WHEN `--repo` 옵션이 없으면 THE SYSTEM SHALL specs 경로를 git 레포지토리 루트로 간주한다.

5.4 WHEN specs 또는 tests 경로가 존재하지 않는 디렉터리이면 THE SYSTEM SHALL 오류 메시지를 stderr에 출력하고 종료 코드 2를 반환한다.

5.5 WHEN git 명령 실행에 실패하면 THE SYSTEM SHALL 오류 내용을 stderr에 출력하고 종료 코드 1을 반환한다.

### 6. 순수성 보증

6.1 THE SYSTEM SHALL `domain/` 패키지 내 모든 모듈에서 `subprocess`, `pathlib`, `os`, `io`, `git` 관련 import가 없어야 한다 (기존 `test_purity` 시험으로 집행).

## Glossary

- **표류 곡선 (DriftCurve)**: 커밋 시계열에 걸친 ghost_count·expired_count 추이 데이터.
- **커밋 스냅샷 (CommitSnapshot)**: 특정 커밋 해시 시점의 계약·시험 파일 집합.
- **커밋 결과 (CommitResult)**: 커밋 해시, commit_date, ghost_count, expired_count로 이루어진 감사 결과 한 행.
- 나머지 용어(계약, 시험, 유령 인용, 만료 등)는 SPEC.md 유비쿼터스 언어와 동일.
