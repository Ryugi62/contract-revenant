# Contract Revenant — SPEC

작성 2026-11-21 (Kiroween 2026 시작 이후 신규 레포, 볼트 코드 복사 없음. 볼트 실측값은 입력 데이터로만 쓴다).

## 목적
AI 에이전트가 코드를 빠르게 바꿀수록 요구사항(계약)은 조용히 썩는다. 이 도구는 SPEC 폴더와 시험 폴더를 읽어
「시험이 한 번도 부르지 않은 계약」과 「시험보다 늦게 고쳐져서 검증이 낡은 계약」을 센다.

## 유비쿼터스 언어 (코드 이름과 동일)
- **계약 (Contract)**: SPEC 파일 하나. 이름 = 파일명에서 `.md`를 뗀 것 (예: `SPEC-incident-audit`). 속성: `name`, `changed_at`(마지막 수정 시각, epoch초).
- **시험 (TestFile)**: 시험 파일 하나. 속성: `name`, `text`, `changed_at`.
- **인용 (Citation)**: 시험 본문에 계약 이름이 단어 경계로 나타남. 경계 = 앞뒤가 영숫자·`_`·`-`이 아님. (`--loose`면 단순 부분 문자열.)
- **유령 인용 (GhostCitation)**: 어떤 시험도 인용하지 않은 계약. 시험이 부르지 않으니 「검증됨」이라 말할 근거가 없다.
- **검증됨 (Verified)**: 인용 시험이 1개 이상 있는 계약.
- **만료 (Expired)**: 검증됨이면서 `계약.changed_at > max(인용한 시험들의 changed_at)`. 즉 계약이 마지막 검증 뒤에 바뀜.
- **만료 간격 (ExpiryGap)**: 만료 계약의 `changed_at − max(시험 changed_at)` (일).

## 성공 조건 (숫자)
1. 계약 N건·시험 M건 입력에서 `ghost_count + verified_count == N` (항상).
2. 만료 건수 ≤ 검증됨 건수.
3. 볼트 입력(207 SPEC·1,200여 시험) 실행 결과가 실측 기준(유령 41·만료 18)과 같은 자릿수이며 차이는 이유가 기록된다 (`projects/kiroween-2026/실측/단위1-2026-11-21.md`).
4. 시험 ≥ 10개 전부 통과, 도메인 코드는 파일·git·네트워크 import 0건 (시험 `test_domain_purity`로 집행).

## Given / When / Then
- Given 시험이 하나도 인용하지 않는 계약 A / When 감사 / Then A는 유령 인용이고 ghost_count=1.
- Given 계약 B를 시험 T가 인용하고 B.changed_at < T.changed_at / When 감사 / Then B는 검증됨, 만료 아님.
- Given B.changed_at > T.changed_at / When 감사 / Then B는 만료, 간격 = 그 차이(일).
- Given `SPEC-foo`와 `SPEC-foo-bar`가 있고 시험이 `SPEC-foo-bar`만 적음 / When 감사 / Then `SPEC-foo`는 유령 (경계 규칙).
- Given 계약 C를 시험 T1(오래됨)·T2(C보다 새것)가 함께 인용 / When 감사 / Then C는 만료 아님 (기준은 인용 시험 중 가장 늦은 것).
- Given 계약 0건 / When 감사 / Then 0·0·0 출력, 오류 없음.

## 구조 (Clean Architecture)
`domain/`(순수: Contract·TestFile·audit) ← `application/`(AuditReport 서식) ← `adapters/`(파일시스템·git 읽기) ← `cli.py`.
역방향 import 금지.

## 비목표
시험이 계약을 실제로 검증하는지(의미)는 재지 않는다 — 문자열 인용과 시각 비교만. 자동 수정은 하지 않는다. 네트워크 사용 없음.

## Kiro 연동
`.kiro/specs/contract-audit/`(requirements·design·tasks), `.kiro/steering/`(제품·구조·언어 규칙), `.kiro/hooks/`(파일 저장 시 감사 실행). 내용은 이 SPEC과 일치해야 한다.
