# CLI Banner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Full branded banner on `--help`; one-line compact header on scan runs.

**Architecture:** All rendering lives in `doxxx/cli/banner.py`. `help_formatter.py` calls `print_full_banner()`; `__main__.py` calls `print_banner(route=...)`. Module counts come from file globbing, with no imports.

**Tech Stack:** Python 3.10+, Rich.

**Spec:** `docs/superpowers/specs/2026-12-13-cli-banner-design.md`

## Global Constraints
- Colors only from `doxxx/cli/theme.py` tokens.
- Plug copy: `legit{biz} —research`, `research.legitbiz.xyz`, `we find it before they do.`
- Tagline: `the internet has a better memory than your ex.`
- Full banner fits in 80 columns.

## Review Focus
- Terminal narrower than 80 columns: the wordmark must not wrap into garbage. Below 60 columns, fall back to the compact header.
- `NO_COLOR` set / piped output: renders plain text, with no escape codes.
- A missing scan folder (e.g. `phone_scan` absent): counts must still work; skip that folder.
- `--no-banner`: neither banner prints.
- `print_help(file=...)` (argparse internal path): stays plain, with no banner.

---

### Task 1: Banner module

**Files:** Modify `doxxx/cli/banner.py`; Test `tests/test_banner.py`

**Interfaces — Produces:**
- `count_modules(root: Path | None = None) -> tuple[int, int]` returns (modules, categories) across `user_scan`, `email_scan`, `phone_scan`.
- `route_label(tor: bool, proxy_count: int) -> tuple[str, bool]` returns (label, safe): `("tor", True)`, `("proxy ×N", True)`, `("direct", False)`.
- `print_full_banner(console=None) -> None`
- `print_banner(route: tuple[str, bool] | None = None, console=None) -> None` (the compact header)

- [ ] Tests: `count_modules` on a tmp tree (2 categories, 3 files plus `__init__.py`, plus a missing phone dir) == (3, 2); `route_label` for all 3 cases; the full banner recorded at width 80 contains `legit{biz} —research`, `we find it before they do.`, and `research.legitbiz.xyz`, with no line over 80 columns; at width 50 it renders the compact header and no `██`; the compact header is a single line containing `route: direct`.
- [ ] Implement; run `pytest tests/test_banner.py`.

### Task 2: Wire in + house-style note

**Files:** Modify `doxxx/cli/help_formatter.py` (replace the header block with `print_full_banner()`), `doxxx/__main__.py` (pass `route_label(args.tor, proxy_manager.count())`), and `AGENTS.md` (add a "Visual identity — legit{biz} house style" section).

- [ ] Run `ruff check .`, `mypy doxxx`, `pytest`, then `doxxx --help` and `doxxx -u test --no-banner` by hand; commit.
