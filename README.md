# Contract Revenant

Finds the acceptance criteria your green tests no longer prove.

- **Ghost** — a criterion no test cites (by name, or by Kiro's `Validates: Requirements x.y` tag).
- **Expired** — a criterion edited *after* the last test that cites it changed.
- **Drift curve** — the same audit replayed over git history.

On this repo, built spec-first with Kiro: **207 tests pass, and 94 of 132 acceptance criteria are ghosts (71.2%)**. In the four specs other than `html-report` it is 93 of 116 (80.2%). (The demo video was recorded at an earlier commit: 185 tests, 96 of 121. Since then eleven criteria were added with their tests first, and two old ghosts were exorcised.)

Live report on a real 12-week codebase (redacted): https://ryugi62.github.io/contract-revenant/
Haunted report of this repo's own `.kiro/specs`: https://ryugi62.github.io/contract-revenant/haunted/

![Live report: 60 of 219 contracts (27.4%) can no longer be trusted — 44 ghosts, 16 expired](docs/evidence/live-report.png)

## Run it (Python 3.9+, no dependencies outside the test suite)

```
python3 -m revenant kiro .                         # 94 of 132 acceptance criteria are ghosts (71.2%)
python3 -m revenant kiro . --list                  # name every ghost / expired criterion
python3 -m revenant kiro . --max-ghost-pct 50      # CI gate: exit 1 above 50%
python3 -m revenant haunt . --out report.html      # self-contained HTML report
python3 -m pytest -q                               # 207 passed
```

No network access and no AI in the measuring loop: it reads local files and `git log` only.

## Kiro

Everything Kiro produced lives in [`/.kiro`](.kiro): 5 specs (`contract-audit`, `drift-curve`, `kiro-spec-audit`, `haunted-report`, `html-report`), 3 agent hooks (`audit-on-test-save`, `Haunt Save Hook`, `Ghost guard` on PostTaskExec) and 5 steering docs. The `contract-audit` skeleton and the `html-report` spec were written with another AI assistant (Claude Code); the `drift-curve`, `kiro-spec-audit` and `haunted-report` implementations were written by Kiro's agent.

## Scope

Revenant checks traceability and timing — not whether a test truly verifies its criterion.

## License

MIT — see [LICENSE](LICENSE).
