# CLI banner (help screen + compact run header) — design

## Intent
Give doxxx a recognizable, branded entry point. `--help` (and a bare `doxxx`)
shows a full banner: a big DOXXX wordmark, the legit{biz} —research plug, and a
live readout. Every scan run shows a one-line compact header with the same
plug. This is a legit{biz} house style and must be recorded in `AGENTS.md`.

## Approaches
- **A: Wordmark (picked).** ANSI Shadow block DOXXX wordmark, stats strip,
  plug block, and a rotating tip. Compact: one hairline row. Most
  recognizable, fits in 80 columns, and stays out of the way on runs.
- B: Case-file box with redaction bars. Distinctive, but noisy on every run.
- C: Radar + system readout. Fun, but hard to keep readable.

## Design
- Full banner (`print_full_banner`), used by `ResearchNoirArgumentParser.print_help`:
  - 6-line emerald wordmark; right side: version, `local-first osint`,
    `{zero telemetry}`, `{zero rent}`.
  - Tagline: "the internet has a better memory than your ex."
  - Stats strip: module count, category count, vectors, route hint.
    Counts come from scanning `user_scan/`, `email_scan/` and `phone_scan/`
    for module files, without importing them.
  - Plug: `┃ legit{biz} —research   research.legitbiz.xyz` /
    `┃ we find it before they do.`
  - One rotating field tip.
- Compact header (`print_banner(route=...)`), used on scan runs:
  `▄▄ doxxx vX ─ N modules ─ route: tor ● / proxy ×N ● / direct ▲ ─ legit{biz} —research`.
- `--no-banner` suppresses both. `NO_COLOR` and non-TTY output render plain
  (Rich handles this).
- Palette is limited to the tokens in `doxxx/cli/theme.py`.

## Left to the builder
Tip wording, exact column layout under 80 columns, and test shape.
