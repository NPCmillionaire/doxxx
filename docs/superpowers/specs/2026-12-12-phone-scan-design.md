# Phone scan + target auto-detection — design

Approved in conversation 2026-12-12.

## Intent
Add phone numbers as a third target type, matching doxxx's "find out how much of
you is already out there" framing, and make targets quicker to type.

## Goals
- `-ph/--phone` and `-pf/--phone-file`, alongside `-u/-e/-uf/-ef`.
- Bare positional target with type auto-detection:
  - `local@domain` → email; leading `@handle` → username
  - leading `+` or digits/separators only → phone
  - anything else → username
  Explicit flags override detection.
- New `doxxx/phone_scan/<category>/<site>.py` scan type (async
  `validate_<site>(phone)` → `Result`), same rules as email modules.
- Numbers normalized to E.164 (`phonenumbers`, default region US) before scanning.
- Modules (v1):
  - `info/numberinfo` — offline: validity, country, region, carrier, line type, timezones.
  - `people_search/cyberbackgroundchecks` — **exposure check only**: reports whether a
    listing exists for the number, the listing URL and the site's opt-out link.
- JSON/CSV/PDF export (`phone` key), MCP tool support.

## Non-goals / anti-goals
- Never extract or store names, addresses, relatives, ages or other listing contents
  from people-search sites. Presence + URL + opt-out link only.
- No bot-wall bypass for people-search sites: a challenge/block returns `Result.error`.
- Cross-scan pivots from phone results (none: modules expose no identifiers to pivot on).
- Shell sigils `#`/`$` (shell comment / variable expansion make them unusable).

## Approaches considered
1. Separate phone orchestrator copying email_orchestrator — duplicate ~300 lines.
2. **Parametrize email_orchestrator with a scan `kind` ("email"|"phone")** — chosen;
   phone modules share the email async semantics ("Registered/Not Registered").
3. Generic N-kind refactor of the user+email orchestrators — too broad for this change.

## Left to the builder
Registration-check modules (e.g. sites that reveal whether a phone has an account)
are follow-ups: each needs live verification against a known-registered and an
unregistered number per CONTRIBUTING.md.
