# Design — html-report

- `application/html_report.py`
  - `untrusted(rep) -> (n, total, pct)` and `headline(rep) -> str` (Req 1.1, 1.3)
  - `redact(rep) -> AuditReport` — names mapped to `contract-NNN` by sorted original name; gaps kept aligned with expired names (Req 3.3)
  - `parse_drift_csv(text) -> List[CommitResult]` — pure text parsing, file order kept (Req 4)
  - `drift_svg(rows) -> str` — 640×200 viewBox, two polylines (ghost solid, expired dashed), first/last date labels (Req 4.1)
  - `render_html(rep, title, drift_rows=None, generated_at="") -> str` — `html.escape` on every dynamic string, inline `<style>` only (Req 3.1, 3.2)
- `cli.py`: `report_main(argv)`; `__main__` dispatch `report` like `drift-curve`. Reads CSV file text, calls pure functions, writes FILE (Req 5).
- Visual: one headline, five tiles, then lists. System font stack, one accent colour, no external assets.
