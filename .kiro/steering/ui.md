---
inclusion: always
---
# UI Rules — user-facing screens

## Layout priority
- Lead every screen with **one key number**: the ghost line (`G of N acceptance criteria are ghosts (P%)`).
- Each screen exposes **at most one primary action**.

## Language
- Plain words over jargon: "ghosts" not "GhostCitation entities", "expired" not "ExpiryGap instances".
- Metric values carry their unit: "3 days", "42 criteria", "12%".

## Accessibility
- All text/background pairs meet **WCAG AA** contrast (≥ 4.5 : 1 for normal text, ≥ 3 : 1 for large text).
- Animated elements respect `prefers-reduced-motion`: replace motion with an instant state change.

## Self-contained delivery
- **No external fonts, scripts, or CDNs.** Everything a browser needs is inline in the single file.
- The report must be **fully readable offline** as a single `.html` file.

## Visual palette — "graveyard at night"
- Background: `#0d0f14` (near-black)
- Surface: `#1a1d26` (dark slate)
- Border / muted: `#2e3245`
- Body text: `#c8cdd8` (light grey, AA on background)
- Heading text: `#e8ecf4` (near-white)
- **Accent**: `#7c5cbf` (muted violet — primary action, links, highlights)
- Ghost indicator: `#9e6b4a` (dusty amber)
- Expired indicator: `#e0b04a` (candle flame — revised 2026-12-04; moss green read as "trusted")
- Never use pure white (`#ffffff`) as a text colour on dark backgrounds — it blows contrast for dark-adapted eyes.

## SVG / chart rules
- Inline SVG only — no `<img src="…">`, no `<canvas>`, no external chart libraries.
- Axes and labels must pass WCAG AA contrast against the chart background.

