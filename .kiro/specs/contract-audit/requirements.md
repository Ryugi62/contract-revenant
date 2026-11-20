# 요구사항 — 계약 감사 (SPEC.md의 Given/When/Then과 동일)
1. WHEN 어떤 시험도 계약 이름을 인용하지 않으면 THE SYSTEM SHALL 그 계약을 유령 인용으로 센다.
2. WHEN 시험이 계약을 인용하고 계약의 마지막 수정이 인용 시험들의 가장 늦은 수정보다 늦으면 THE SYSTEM SHALL 만료로 센다.
3. WHEN 계약 이름이 다른 계약 이름의 접두어(`SPEC-foo` / `SPEC-foo-bar`)이면 THE SYSTEM SHALL 단어 경계로 구분한다.
4. THE SYSTEM SHALL 항상 유령 + 검증됨 = 전체 계약 수를 유지한다.
5. WHEN 계약이 0건이면 THE SYSTEM SHALL 오류 없이 0을 출력한다.
