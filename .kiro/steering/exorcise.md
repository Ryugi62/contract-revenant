---
inclusion: manual
---
# Exorcise ghosts (pull into chat with #exorcise)
1. Run `python3 -m revenant kiro . --list` and note the ghost count.
2. Pick at most 8 ghost criteria from ONE feature so the diff stays reviewable.
3. For each: add `Feature: <feature>` and `Validates: Requirements <id>` to the test that genuinely checks it, or write a focused test that does.
4. Never tag a test that does not verify the criterion. If a criterion cannot be tested, leave it a ghost and say why.
5. Run `python3 -m pytest -q`, rerun the audit, report before/after.
