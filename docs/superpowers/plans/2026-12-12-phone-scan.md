# Phone Scan + Target Auto-Detection Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add phone numbers as a third doxxx target type with its own `phone_scan/` modules, plus a bare positional target with type auto-detection.

**Architecture:** Phone reuses the email async orchestrator, parametrized by a scan `kind` ("email"|"phone"). Module discovery (`load_categories`, `find_module`, `find_category`, `is_loud`) gains a `kind` path. `Result` gains `is_phone` so exports key the target as `phone`.

**Tech Stack:** Python 3.10+, argparse, asyncio, httpx/curl_cffi, `phonenumbers` (new dependency), pytest.

**Spec:** `docs/superpowers/specs/2026-12-12-phone-scan-design.md`

## Global Constraints
- New runtime dependency: `phonenumbers>=8.13,<10`.
- Default region for national-format numbers: `US`.
- People-search modules never extract listing contents (names, addresses, relatives, ages); presence + URL + opt-out URL only.
- Bot challenge / block → `Result.error(...)`, never a verdict, never a bypass.
- CLI: `-ph/--phone`, `-pf/--phone-file`; positional `target` optional.
- Gates: `ruff check .`, `mypy doxxx`, `pytest`.

## Review Focus
- Phone with separators/parens (`(212) 555-0143`, `212.555.0143`) → normalized to `+12125550143`.
- Bare 10-digit-looking username like `1234567890` → detected as phone (documented; `-u` overrides).
- Invalid phone (`+1 000`) via `-ph` → clear error, exit 1.
- Positional target combined with `-u/-e/-ph` → error "use either a positional target or a target flag".
- `-c`/`-m` with phone target resolve against `phone_scan`, not email.

---

### Task 1: Phone parsing + target detection (`doxxx/core/phone.py`)
**Files:** Create `doxxx/core/phone.py`; Test `tests/test_phone.py`; Modify `pyproject.toml`, `requirements.txt`.
**Produces:**
- `normalize_phone(raw: str, region: str = "US") -> str | None` — E.164 or None if not a valid number.
- `phone_info(e164: str) -> dict[str, str]` — keys: `country`, `region`, `carrier`, `line_type`, `timezones`, `international`.
- `detect_target_kind(raw: str) -> tuple[Literal["email","phone","username"], str]` — returns kind and cleaned value (`@handle` → `handle`).

- [ ] Tests: `normalize_phone("(212) 555-0143") == "+12125550143"`; `normalize_phone("+44 20 7946 0958") == "+442079460958"`; `normalize_phone("hello") is None`; `detect_target_kind("a@b.com") == ("email","a@b.com")`; `detect_target_kind("@johndoe") == ("username","johndoe")`; `detect_target_kind("+1 212 555 0143")[0] == "phone"`; `detect_target_kind("212-555-0143")[0] == "phone"`; `detect_target_kind("john_doe") == ("username","john_doe")`; `phone_info("+12125550143")["country"] == "US"`.
- [ ] Run → fail; implement (phone regex `^\+?[\d\s().-]{7,}$` gates phone detection); run → pass; commit.

### Task 2: Scan-kind plumbing in helpers, Result, email orchestrator
**Files:** Modify `doxxx/core/helpers.py`, `doxxx/core/result.py`, `doxxx/core/email_orchestrator.py`; Create `doxxx/phone_scan/__init__.py`; Create `doxxx/core/phone_orchestrator.py`; Test `tests/test_phone_orchestrator.py`.
**Produces:**
- `load_phone_categories(no_nsfw: bool = False) -> Dict[str, Path]` (folder `phone_scan`); `find_phone_module(name) -> List[ModuleType]`; `find_category` also recognizes phone categories; `LOUD_MODULES` tolerates a missing `"phone"` key.
- `Result.is_phone: bool`; `to_dict()` renames `username` → `phone` when set; labels use Registered/Not Registered.
- `email_orchestrator._async_worker/_run_batch(..., kind: str = "email")` — kind="phone" sets `is_phone=True`, `is_email=False`, fallback category "Phone".
- `phone_orchestrator.run_phone_module_batch(modules, phone, config)`, `run_phone_category_batch(path, phone, config)`, `run_phone_full_batch(phone, config) -> List[Result]`.
- [ ] Tests: Result with `is_phone=True` → `to_dict()["phone"] == target` and status label "Registered"; `run_phone_module_batch` with a stub module returning `Result.taken()` yields one result with `is_phone` and category set. Run → fail; implement; run full `pytest` → pass; commit.

### Task 3: Phone modules
**Files:** Create `doxxx/phone_scan/info/numberinfo.py`, `doxxx/phone_scan/people_search/cyberbackgroundchecks.py` (+ `__init__.py` if siblings have them).
- `async validate_numberinfo(phone) -> Result` — `taken(extra=phone_info(...))` for valid numbers, `error` otherwise.
- `async validate_cyberbackgroundchecks(phone) -> Result` — GET `https://www.cyberbackgroundchecks.com/phone/<NNN-NNN-NNNN>` (US/CA numbers only; others → error "US/CA numbers only") via `impersonate_request`. Cloudflare challenge (403 / "Managed Challenge" / "Just a moment") → `Result.error("Blocked by bot challenge — check manually", url=<listing url>)` with `extra={"opt_out": "https://www.cyberbackgroundchecks.com/removal"}`. Found/not-found verdicts only on explicit markers; **no content extraction**.
- [ ] Live test both modules (`doxxx -ph "+1 212 555 0143" -m numberinfo,cyberbackgroundchecks --all`); per AGENTS.md, no unit tests for modules. Commit.

### Task 4: CLI wiring
**Files:** Modify `doxxx/__main__.py`; Test `tests/test_cli_targets.py`.
- Add `-ph/--phone`, `-pf/--phone-file` to the mutually exclusive group; positional `target` (nargs="?"). Resolve into a single `kind` before dispatch; phone path validates via `normalize_phone`, skips permutations/--email-domains/--cross-scan (warn and ignore cross-scan), dispatches to phone orchestrator for full/-c/-m; `--hudson` with phone → error.
- Extract `resolve_target(args) -> tuple[str, list[str]]` (kind, targets) as a pure function for testing.
- [ ] Tests: Review Focus items 3–4 plus `resolve_target` for positional email/phone/@user and `-ph`. Run → fail; implement; run → pass; commit.

### Task 5: MCP + docs
**Files:** Modify `doxxx/mcp/*` (add phone scan tool mirroring email tool), `docs/FLAGS.md`, `README.md`; Test existing `tests/test_mcp_handlers.py` extended with phone tool listing.
- [ ] Test, implement, `ruff check . && mypy doxxx && pytest`, commit.
