# Requirements — Contract audit (same as the Given/When/Then in SPEC.md)
1. WHEN no test cites a contract name THE SYSTEM SHALL count that contract as a ghost citation.
2. WHEN a test cites a contract and the contract's last change is later than the latest change among its citing tests THE SYSTEM SHALL count it as expired.
3. WHEN one contract name is a prefix of another (`SPEC-foo` / `SPEC-foo-bar`) THE SYSTEM SHALL tell them apart by word boundaries.
4. THE SYSTEM SHALL always keep ghost + verified = total number of contracts.
5. WHEN there are 0 contracts THE SYSTEM SHALL print 0 without an error.
