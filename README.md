<div align="center">

```text
  ▄▄     _
  ██  __| | _____  ____  ____  __
     / _` |/ _ \ \/ /\ \/ /\ \/ /
    | (_| | (_) >  <  >  <  >  <
     \__,_|\___/_/\_\/_/\_\/_/\_\

  legitbiz[research] // the most comprehensive local-first OSINT search tool
```

### *the internet has a better memory than your ex — and worse boundaries.*

**find out how much of you is already out there. before someone with a bigger budget does.**

[![tests](https://github.com/legitbizXYZ/doxxx/actions/workflows/tests-push.yml/badge.svg)](https://github.com/legitbizXYZ/doxxx/actions/workflows/tests-push.yml)
[![pypi](https://img.shields.io/pypi/v/doxxx?style=flat-square&color=10b981&labelColor=050505)](https://pypi.org/project/doxxx/)
[![vectors](https://img.shields.io/badge/vectors-2%2C818%20modules-34d399?style=flat-square&labelColor=050505)](#01--why-doxxx)
[![zero-key](https://img.shields.io/badge/zero--key%20free-2%2C814%20%2F%202%2C818-38bdf8?style=flat-square&labelColor=050505)](#04--api-keys--free-first-paid-optional)
![python](https://img.shields.io/badge/python-3.10%2B-71717a?style=flat-square&labelColor=050505&logo=python&logoColor=10b981)
![license](https://img.shields.io/badge/license-MIT-71717a?style=flat-square&labelColor=050505)
[![legit{biz} —research](https://img.shields.io/badge/legit%7Bbiz%7D-%E2%80%94research-10b981?style=flat-square&labelColor=050505)](https://research.legitbiz.xyz)

[`[why doxxx]`](#01--why-doxxx) · [`[install]`](#02--install) · [`[quickstart]`](#03--quickstart) · [`[api keys]`](#04--api-keys--free-first-paid-optional) · [`[workflows]`](#05--workflows) · [`[tips]`](#06--field-tips--operator-traps) · [`[engine]`](#07--how-the-engine-thinks) · [`[library]`](#08--python-library-mode) · [`[docs]`](#09--documentation)

<sub><code>{zero telemetry}</code> · <code>{zero paywalls}</code> · <code>{zero cloud logins}</code> · <code>{zero rent}</code></sub>

<br/>

<img src="https://raw.githubusercontent.com/legitbizXYZ/doxxx/main/docs/assets/demo.gif" alt="doxxx live OSINT reconnaissance demo in the terminal" width="880" />

</div>

---

## [01] // why doxxx

`saas{osint}` portals want $300/month to wrap public HTTP endpoints in a sluggish React dashboard, ration your exports, and quietly log every target you search. meanwhile, open-source recon usually means duct-taping six abandoned repos together: one script for usernames, another for emails, a third for phones, a fourth for breaches, a fifth for proxy rotation, and a prayer that Cloudflare doesn't eat your requests alive.

screw that.

**`doxxx` is the most comprehensive local-first OSINT search tool in a single CLI.** hand it a username, an email address, a phone number, a permutation pattern, or a bulk target list — it auto-detects what you gave it, sweeps **2,818 scan modules across 42 categories**, extracts rich profile metadata, recursively pivots across linked handles and exposed emails, checks infostealer breach logs, routes fail-closed through rotating proxies or Tor, speaks native MCP to your AI agents, and hands you clean JSON, CSV, or Research Noir PDF dossiers.

all on your own metal. `{zero telemetry}`. `{zero subscriptions}`.

### the surface area

| vector | coverage | what `doxxx` actually pulls | keys required? |
| :--- | :--- | :--- | :--- |
| **usernames** (`-u`, `-uf`) | **2,580 modules** · 17 categories | account presence + public metadata (names, bios, avatars, UIDs, follower counts, creation dates, outbound links, verified connections) across `community` (576), `dev` (455), `social` (279), `learning` (267), `gaming` (227), `finance` (149), `creative` (147), `music` (126), `entertainment` (109), `other` (78), `creator` (67), `shopping` (56), `adult` (23), `dating` (9), `donation` (7), `political` (4), `email` (1) | **none** (`$0`) |
| **emails** (`-e`, `-ef`) | **220 modules** · 20 categories | silent registration checks (**169 silent** by default + **51 loud** opt-in via `--allow-loud`) across `learning`, `dev`, `social`, `shopping`, `jobs`, `creator`, `entertainment`, `dating`, `adult`, `news`, `women_health`, `sports`, `community`, `fitness`, `gaming`, `music`, `crm`, `travel`, `hosting`, `other` | **none** (`$0`) |
| **email domain probing** (`--email-domains`) | **41 scopes** · **273 domains** | expand any username into candidate addresses across `global`, `usa`, `uk`, `canada`, `germany`, `france`, `japan`, `korea`, `china`, `nordics`, `brazil`, `india`, `australia`, and 28 more regional scopes (or `all`) | **none** (`$0`) |
| **phone intelligence** (`-ph`, `-pf`) | **18 modules** · 5 categories | offline numbering-plan analysis (`info`: 2), silent account presence with zero SMS/OTP (`accounts`: 4 — Microsoft, Amazon, Facebook, Walmart), privacy-preserving people-search exposure & official opt-out links (`people_search`: 8), plus optional BYOK carrier/VoIP/fraud lookups (`telecom`: 3, `reputation`: 1) | **14 free** · 4 optional BYOK |
| **recursive graph pivoting** (`--cross-scan`) | **4 pivot directions** · up to 5 hops | mines handles, verified OAuth/`rel="me"` links, bio URLs, and exposed emails; sweeps new targets and scores every hit (`confirmed`, `likely`, `candidate`, `conflicting`) | **none** (`$0`) |
| **infostealer exposure** (`--hudson`) | **Hudson Rock Cavalier OSINT API** | correlates usernames and emails against stealer-log infections (malware family, compromise date, OS, computer name, AVs, sample compromised logins) with an explicit privacy prompt | **none** (`$0`) |
| **proxy & Tor engine** (`doxxx proxy`, `--tor`) | **fail-closed pool manager** | built-in public starter fetcher (`doxxx proxy fetch`), private list import (`host:port:user:pass`), TLS validation, sticky per-module routing, automatic `403`/`429`/WAF retry rotation, circuit breaker, per-site cooldowns, credential masking | **none** (`$0`) |
| **AI agent protocol** (`doxxx-mcp`) | **4 native MCP tools over stdio** | `scan_username`, `scan_email`, `scan_phone`, `list_available_modules` for Claude Desktop, Cursor, Antigravity, and local LLM agents | **none** (`$0`) |
| **price surveillance** (`doxxx-track`) | **JSON-LD / OpenGraph / CSS / regex** | companion CLI that tracks competitor product URLs over time in JSON or SQLite and diffs drops (`↓`) and hikes (`↑`) | **none** (`$0`) |
| **exports** (`-f json\|csv\|pdf`) | **3 structured formats** | atomic-append JSON arrays, header-aware CSV, and Research Noir PDF dossiers with embedded avatars (or `--no-pdf-media`) | **none** (`$0`) |

> **anti-false-positive engineering:** `doxxx` doesn't blindly trust HTTP 200s. modules verify explicit markers for *both* found and not-found states, and bot-walled targets run through dual-transport `httpx` (HTTP/2) + `curl_cffi` Chrome TLS fingerprint impersonation. a blocked response reports `Error` — never a fake verdict.

---

## [02] // install

pick your package manager. everything runs locally on Python 3.10+.

```bash
# homebrew (macOS / Linux)
brew install legitbizXYZ/tap/doxxx

# PyPI (recommended)
pip install doxxx
uv tool install doxxx

# optional extras: native MCP server and/or Research Noir PDF dossiers
pip install "doxxx[mcp]"
pip install "doxxx[pdf]"
pip install "doxxx[mcp,pdf]"

# straight from main
uv tool install git+https://github.com/legitbizXYZ/doxxx

# Nix (zero-install ephemeral run)
nix run github:legitbizXYZ/doxxx/main -- --help
```

installing `doxxx` registers three binaries on your `PATH`:

- `doxxx` — main OSINT reconnaissance CLI + `doxxx proxy` pool manager
- `doxxx-mcp` — stdio Model Context Protocol server (requires `doxxx[mcp]`)
- `doxxx-track` — companion competitor price tracker

---

## [03] // quickstart

you don't even have to remember the target flag. throw an identifier at `doxxx` and let it route itself:

```bash
# auto-detected bare targets
doxxx johndoe@gmail.com                  # detected → email (220 modules)
doxxx "+1 212 555 0143"                  # detected → phone (18 modules)
doxxx johndoe                            # detected → username (2,580 modules)
doxxx @12345678                          # leading @ forces username (not phone)

# explicit targets, regions & bulk lists
doxxx -u johndoe                         # single username scan
doxxx -e johndoe@gmail.com               # single email scan
doxxx -ph "020 7946 0958" --region GB    # national-format UK number → E.164
doxxx -uf handles.txt -o hits.json       # bulk username sweep
doxxx -ef emails.txt -o hits.csv         # bulk email sweep
doxxx -pf phones.txt --region US         # bulk phone sweep

# recursive pivoting & infostealer logs
doxxx -e johndoe@gmail.com --cross-scan  # email → handles → secondary emails
doxxx -e johndoe@gmail.com --hudson      # check Hudson Rock stealer logs

# inspect the arsenal
doxxx -lu                                # list all 2,580 username modules
doxxx -le                                # list all 220 email modules (+ loud tags)
doxxx -lp                                # list all 18 phone modules
doxxx --list-email-domains               # list all 41 email domain scopes (273 domains)
```

by default, `doxxx` prints **hits only** (keeping terminal output surgical). pass `--all` to stream misses, skips, and errors, and `-v` to display full URLs inline.

---

## [04] // api keys — free first, paid optional

most OSINT tools ask for a credit card before they check a single handle. `doxxx` flips the order: **start at `$0` with zero accounts**, layer in **free-tier keys** when you want live telecom and fraud-risk telemetry on phone scans, and only touch pay-as-you-go if you need carrier-grade `MCC`/`MNC` resolution.

### the key ladder (best free options on top)

| priority | tier | service | env var / `config.json` key | free quota & card? | what it unlocks in `doxxx` |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **0** | **`[ZERO-KEY ★]`** | **built-in `doxxx` stack** (2,814 modules + Hudson Rock + Tor + `doxxx proxy fetch`) | *none* | **unlimited · `$0` · no signup** | all 2,580 username modules, all 220 email modules, 14/18 phone modules (offline `numberinfo` & `numberingplan`, silent Microsoft/Amazon/Facebook/Walmart account checks, 8 people-search exposure & opt-out checks), `--cross-scan`, `--hudson`, `doxxx-mcp`, `doxxx-track` |
| **1** | **`[FREE ★]`** | **[IPQualityScore](https://www.ipqualityscore.com/create-account)** (`reputation/ipqualityscore`) | `IPQS_API_KEY` / `ipqs_api_key` | **~1,000 lookups/mo** (~35/day shared pool) · no upfront paid plan | **highest-ROI free phone key.** live active-line check, carrier, line type, `VOIP` & `prepaid` flags, `fraud_score`, `risky`, `recent_abuse`, `spammer`, `leaked`, `do_not_call`, city/region (never scrapes owner names) |
| **2** | **`[FREE]`** | **[Numverify / APILayer](https://numverify.com/product)** (`telecom/numverify`) | `NUMVERIFY_API_KEY` / `numverify_api_key` | **100 lookups/mo** · free forever · **no credit card** | live carrier lookup, line type (`mobile`, `landline`, `voip`), country/location, international & local formatting *(set `NUMVERIFY_USE_HTTP=1` if on a legacy HTTP-only free plan)* |
| **3** | **`[FREE]`** | **[AbstractAPI Phone](https://app.abstractapi.com/users/signup)** (`telecom/abstractapi`) | `ABSTRACTAPI_PHONE_KEY` / `abstractapi_phone_key` | **100 free lookups** · **no credit card** | independent second-opinion validation for carrier, line type, location, and format normalization |
| **4** | **`[TRIAL / PAYG]`** | **[Twilio Lookup v2](https://www.twilio.com/try-twilio)** (`telecom/twilio`) | `TWILIO_ACCOUNT_SID` + `TWILIO_AUTH_TOKEN` / `twilio_account_sid`, `twilio_auth_token` | **free trial** (no card, includes trial units) · then ~$0.008/lookup | carrier-grade `line_type_intelligence`: authoritative carrier name, mobile/landline/fixed-VoIP/non-fixed-VoIP, `MCC` & `MNC` network codes (never requests personal caller names) |

> **if you only grab one key:** get **`IPQS_API_KEY`** first. one free signup immediately turns a bare phone number into an active-line + carrier + VoIP + prepaid + spam/fraud + leaked-number signal. add **`NUMVERIFY_API_KEY`** and **`ABSTRACTAPI_PHONE_KEY`** for free carrier cross-verification. leave Twilio for high-stakes carrier/ported-number audits.

### wiring keys in (two ways)

`doxxx` checks environment variables first, then falls back to `"api_keys"` inside its config file (honoring `DOXX_CONFIG`). keys are automatically redacted (`***`) if an upstream HTTP client throws an error.

**option A — shell environment (quick & ephemeral):**

```bash
# free tier stack ($0, no credit card)
export IPQS_API_KEY="your_ipqs_key"
export NUMVERIFY_API_KEY="your_numverify_key"
export ABSTRACTAPI_PHONE_KEY="your_abstractapi_key"

# optional: carrier-grade upgrade
export TWILIO_ACCOUNT_SID="ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
export TWILIO_AUTH_TOKEN="your_twilio_auth_token"

# verify immediately against the telecom & reputation categories
doxxx -ph "+1 212 555 0143" -c telecom,reputation --all
```

**option B — persistent local config file (`chmod 600`, survives package upgrades):**

```bash
mkdir -p ~/.config/doxxx
cat <<'EOF' > ~/.config/doxxx/config.json
{
  "auto_update_status": true,
  "auto_hudson_prompt": true,
  "auto_loud_single_module_prompt": true,
  "api_keys": {
    "ipqs_api_key": "your_ipqs_key",
    "numverify_api_key": "your_numverify_key",
    "abstractapi_phone_key": "your_abstractapi_key",
    "twilio_account_sid": "",
    "twilio_auth_token": ""
  }
}
EOF
chmod 600 ~/.config/doxxx/config.json

# add to ~/.zshrc or ~/.bashrc so upgrades never overwrite your keys
export DOXX_CONFIG="$HOME/.config/doxxx/config.json"
```

---

## [05] // workflows

real recon isn't one command — it's chaining signals cleanly without burning your IP or drowning in noise. here are seven field-tested workflows you can copy verbatim.

### workflow 1 // the self-audit (find your footprint & nuke broker listings)

```text
  [username + email] ──► full sweep + cross-scan ──► Hudson Rock stealer check
                                                            │
  [phone number]     ──► silent accounts + 8 data brokers ──┴──► PDF dossier + opt-out links
```

```bash
# 1. audit your primary handle and follow every exposed link/email into a PDF dossier
doxxx -u yourhandle --cross-scan -f pdf -o output/self_audit_handle.pdf

# 2. audit your main email (include --allow-loud ONLY on accounts you own)
doxxx -e you@example.com --cross-scan --allow-loud -f json -o output/self_audit_email.json

# 3. check if either identifier turned up in infostealer malware logs
doxxx -u yourhandle --hudson
doxxx -e you@example.com --hudson

# 4. check your phone across silent accounts & 8 people-search brokers;
#    prints a clean table with direct removal / opt-out links at the end
doxxx -ph "+1 555 123 4567" --all
```

data brokers will happily sell your phone number for $1.99 while burying their opt-out form six menus deep. `doxxx` checks `cyberbackgroundchecks`, `whitepages`, `truepeoplesearch`, `fastpeoplesearch`, `spokeo`, `beenverified`, `usphonebook`, and `radaris`, refuses to scrape or hoard PII, refuses to play CAPTCHA-bypass games, and hands you a clean `exposure & opt-out links` table at the bottom of the scan.

---

### workflow 2 // zero-collision deep graph pivot (`--cross-scan`)

every `alex` on the internet is actually seven different guys across four time zones. when accuracy matters more than dragnet volume, run **two-stage pivoting**: lock onto verified graph hops first, then widen deliberately.

```text
  target@domain.com
       │
       ├──► Gravatar (verified) ──► github.com/alt_handle ──► bio: dev@brand.io
       │                                                          │
       └──► [stage 1: sweep=0, depth=2] zero handle collisions ◄──┘
            [stage 2: sweep=5, depth=2] full sweep + confidence scoring
```

```bash
# stage 1: surgical precision — follow ONLY platform-verified links across 2 hops,
#          never guessing handles on unlinked sites (zero collisions)
doxxx -e target@domain.com \
  --cross-scan \
  --cross-links verified \
  --cross-emails verified \
  --cross-sweep 0 \
  --cross-depth 2 \
  -f json -o output/verified_graph.json

# stage 2: widen the net — sweep top 5 discovered targets across all modules,
#          then filter exported JSON down to confirmed & likely hits only
doxxx -e target@domain.com \
  --cross-scan \
  --cross-depth 2 \
  --cross-sweep 5 \
  -f json -o output/full_pivot.json

jq '[.[] | select(.status == "Found" or .status == "Registered")
         | select(.extra.confidence == "confirmed" or .extra.confidence == "likely" or .extra.confidence == null)]' \
  output/full_pivot.json
```

---

### workflow 3 // ghost recon behind smart proxy pools or Tor

getting slammed with `403`, `429`, or regional geo-blocks? build a persistent, latency-ranked proxy pool once — or route fail-closed through Tor.

```text
  doxxx proxy fetch / add ──► TLS probe (gstatic/generate_204) ──► ~/.config/doxxx/proxies.txt (0600)
                                                                           │
  doxxx -u target --use-proxies ──► sticky per-module IP ──► 403/429? ──► rotate + cooldown (fail-closed)
```

```bash
# option A: free public starter pool (good for cheap 429/rate-limit workarounds — NOT sensitive OPSEC)
doxxx proxy fetch --limit 25

# option B: import private/residential proxies (supports http/https/socks4/socks5/socks5h & host:port:user:pass)
doxxx proxy add my_proxies.txt --test --prune
doxxx proxy list                                    # credentials auto-masked as ***@host:port

# scan with smart latency-aware rotation + up to 3 automatic retries on block/timeout
doxxx -u targethandle --use-proxies --proxy-retries 3 --no-pdf-media -f pdf -o output/target.pdf

# option C: sensitive target — route fail-closed through local Tor (never leaks real IP)
doxxx -u targethandle --tor -t 25 -C 15
```

---

### workflow 4 // handle-to-email hunting & permutation expansion

you only have a nickname or a naming convention, not an email address. combine `doxxx`'s pattern expansion engine with its **41 regional email-domain scopes (273 provider domains)**:

```bash
# expand separators & digits (always cap permutations with -s!)
doxxx -u "j[_.]doe[0-9]{0-2}" -s 30 -c dev,social

# turn a known handle into candidate emails across global + regional providers
doxxx -u johndoe --email-domains global,usa -c dev,social

# test an email naming pattern directly against specific high-signal sites
doxxx -e "[jJ]ohn[_.]doe@acme.com" -m github,gravatar,adobe,spotify

# probe a bulk handle list across European ISP & webmail domains
doxxx -uf handles.txt --email-domains uk,germany,france -d 0.5 -f csv -o output/eu_emails.csv
```

---

### workflow 5 // phone intelligence triage (offline → silent accounts → brokers → APIs)

run everything from zero-network metadata extraction to carrier/VoIP fraud scoring in one pass:

```bash
# 1. instant offline triage (zero packets sent over the wire)
doxxx -ph "+1 212 555 0143" -c info --all

# 2. silent account presence (Microsoft, Amazon, Facebook, Walmart — zero SMS/OTP triggered)
doxxx -ph "+1 212 555 0143" -c accounts --all

# 3. international national-format batch with --region + proxy rotation + BYOK carrier/reputation APIs
doxxx -pf uk_numbers.txt --region GB --use-proxies -f json -o output/uk_phones.json

# 4. full 18-module sweep (info + accounts + 8 data brokers + configured BYOK telecom/reputation keys)
doxxx "+1 212 555 0143" --all -f pdf -o output/phone_dossier.pdf
```

---

### workflow 6 // autonomous AI OSINT agent via MCP (`doxxx-mcp`)

stop pasting terminal output into chat windows. wire `doxxx-mcp` directly into **Claude Desktop**, **Cursor**, **Antigravity**, or any stdio MCP client so your agent calls `doxxx` natively:

```bash
pip install "doxxx[mcp]"
```

add to `claude_desktop_config.json` or `mcp_config.json`:

```json
{
  "mcpServers": {
    "doxxx": {
      "command": "doxxx-mcp",
      "env": {
        "DOXX_CONFIG": "/path/to/.config/doxxx/config.json"
      }
    }
  }
}
```

**exposed MCP tools:**
- `list_available_modules` — discover valid categories and site names across `username`, `email`, or `phone`
- `scan_username` — username recon with category/module scoping, proxies, and full `--cross-scan` controls
- `scan_email` — silent-by-default email recon with recursive cross-scan pivoting
- `scan_phone` — E.164 / `--region` phone recon (offline info, silent accounts, broker exposure & opt-out links, configured BYOK APIs)

prompt your agent with something like:
> *"use `doxxx` to run a verified-only depth-2 cross-scan on `target@example.com`, filter out `conflicting` hits, and summarize every confirmed developer and social profile in a timeline."*

---

### workflow 7 // competitor price surveillance (`doxxx-track`)

OSINT isn't only people. `doxxx` ships with `doxxx-track` — a local competitor price tracker that pulls schema.org JSON-LD, OpenGraph microdata, or custom CSS/regex selectors (with automatic `curl_cffi` TLS fallback on bot-walled storefronts) and stores full history in JSON or SQLite:

```bash
# register targets (auto-discovers product name & currency from page metadata)
doxxx-track --store prices.sqlite add "https://store-a.example.com/p/widget" -n "Store A" -c USD
doxxx-track --store prices.sqlite add "https://store-b.example.com/item/widget" -n "Store B" -c USD

# baseline check, then run on a cron schedule to catch drops (↓) and hikes (↑)
doxxx-track --store prices.sqlite check
doxxx-track --store prices.sqlite history store-a.example.com/p/widget -l 20
```

see [docs/TRACK.md](docs/TRACK.md) for CSS/regex selectors, proxy routing, and Python library integration.

---

## [06] // field tips & operator traps

hard-won tricks from the actual codebase — none of this is generic filler:

1. **pin `DOXX_CONFIG=~/.config/doxxx/config.json` (`chmod 600`).**
   by default, `config.json` lives inside the installed package directory. setting `DOXX_CONFIG` keeps your API keys and Hudson/loud prompt preferences outside `site-packages`, out of git, and intact across `pip` / `uv` / `brew` upgrades.
2. **kill handle collisions with `--cross-sweep 0 --cross-depth 2`.**
   a sweep tries a handle against every module, which inevitably collides on common names. `--cross-sweep 0` turns guessing off completely and walks only explicit profile links across two hops — fast, cheap, zero false-positive drift.
3. **watch out for opaque platform IDs eating your `--cross-sweep` budget.**
   `doxxx` ranks pivot handles by trust class (`handle` → `verified` → `link`), not prettiness. a verified Spotify link carrying `21jxv335g4w6dikpyyhtlbybq` can outrank a real alias and burn a sweep slot. check the pivot table, then raise `--cross-sweep` (max `20`) or drop to `0`.
4. **remember that 51 email modules are `loud` — and skipped silently during `--cross-scan`.**
   loud modules hit password-reset or verification endpoints that can email the target (less "recon", more "sending a postcard to their inbox"). `doxxx` skips them by default. only pass `--allow-loud` for authorized self-audits, and never during stealth recon.
5. **10 or fewer `-m` modules auto-enable `--all`.**
   running `doxxx -u johndoe -m github,reddit,x` automatically shows `Found`, `Not Found`, and `Error` verdicts without typing `--all` — so you immediately know whether a miss was a clean 404 or a blocked request.
6. **narrow first, sweep second.**
   `-c` and `-m` narrow `--cross-scan` too (`doxxx -u johndoe -c dev,social --cross-scan`). starting with `-c dev,social` turns a 2,800-module sweep into a 3-second surgical check before you commit to a full run.
7. **use `@` to force numeric usernames.**
   bare targets like `doxxx 2125550143` auto-detect as phone numbers. prefix with `@` (`doxxx @2125550143`) whenever a target's handle is all digits.
8. **don't use `doxxx proxy fetch` for sensitive OPSEC targets.**
   public proxies are untrusted and ephemeral — great for cheap `429`/WAF rate-limit workarounds, terrible for privacy. use `--tor` or a private/residential proxy list (`doxxx proxy add`) whenever the query itself is sensitive.
9. **pair metered proxies with `--no-pdf-media`.**
   PDF dossiers download profile avatars by default. passing `--no-pdf-media` skips image fetches so you don't burn residential proxy gigabytes pulling 4K profile pictures.
10. **respect pattern math.**
    `[a-z]{5}` expands to `11,881,376` strings. always pair pattern scans with `-s N` (default cap `100`), scope with `-c`, and add `-d 0.5` or tune `-C` (default `60` user / `25` email, max `500`) so sites don't throttle your exit IP.
11. **re-run `-f json -o case.json` across targets to build a unified dataset.**
    JSON exports atomically append to existing JSON arrays, and CSV exports detect existing headers automatically — so you can scan usernames, emails, and phones into one case file without clobbering prior hits.
12. **script cleanly in CI and cron.**
    combine `--no-banner` + `NO_COLOR=1` + `-f json -o out.json` for zero-ANSI, machine-clean pipelines. override the proxy pool path per project with `DOXX_PROXIES_FILE=./case_proxies.txt`.

---

## [07] // how the engine thinks

<details>
<summary><b><code>$ cat docs/architecture.txt</code></b> — cross-scan classification, confidence scoring & smart proxy internals</summary>

### pivot & confidence model (`--cross-scan`)

every cross-scan hit records `extra.pivot_source` (why it was scanned) and `extra.confidence` (how tightly it binds to the target):

| rating | meaning |
| :--- | :--- |
| `confirmed` | a pivot named this exact `(site, handle)` pair — or 2+ independent sites published the email in their own email field |
| `likely` | profile metadata echoes a confirmed anchor (name, personal domain, or a link back to a confirmed account), or 1 site published the email in its own email field |
| `candidate` | handle is registered, but the site exposes too little metadata to prove or disprove identity (not a negative) |
| `conflicting` | profile metadata names a different person — **never followed** in subsequent `--cross-depth` rounds so you don't wander into a stranger's footprint |

- **link classes (`--cross-links`):** `handle` (site-reported username) · `verified` (OAuth / `rel="me"` proof) · `link` (free-text bio/website URL).
- **email classes (`--cross-emails`):** `field` (structured email field — default `verified` scans these only) · `text` (scraped from bio prose — opt-in via `all`). role/relay addresses (`noreply@`, `@users.noreply.github.com`, RFC 2606 placeholders) are dropped automatically.
- **shared budget (`--cross-sweep`):** caps total full-module sweeps across *all* rounds and *both* usernames and emails (default `3`, max `20`, hard ceiling `4,000` validator calls per cross-scan).

### smart proxy routing (`doxxx proxy`)

- **sticky per-module binding (`ContextVar`):** multi-step checks (CSRF warmup + lookup) stay pinned to one exit IP per attempt across both `httpx` and `curl_cffi` threads so session cookies don't break.
- **automatic retry-on-block rotation:** `403`, `429`, Cloudflare/WAF/DataDome challenges, and transport timeouts (`502`/`503`/`504`/reset) automatically rotate to a different healthy proxy (`--proxy-retries`, default `2` for pools / `1` for single proxy, max `5`).
- **circuit breaker & per-site cooldowns:** 3 consecutive transport failures quarantine a proxy for 60s; a site-specific block cools down only `(proxy, site)` for 30s so that proxy keeps serving other domains; 5+ distinct site blocks with zero successes quarantine a burned IP.
- **fail-closed & masked by default:** `doxxx` never silently falls back to your real IP unless you explicitly pass `--proxy-fallback`. proxy credentials are masked (`***@host:port`) across tables, logs, and errors, and `~/.config/doxxx/proxies.txt` is written atomically with mode `0600`.

</details>

---

## [08] // python library mode

embed the exact same async engine, safety policy (`ScanConfig`), and formatters straight into your own recon pipelines — works identically across username, email, and phone modules:

```python
import asyncio
from doxxx.core import engine
from doxxx.core.formatter import into_json
from doxxx.core.helpers import ScanConfig
from doxxx.user_scan.dev import github
from doxxx.phone_scan.info import numberinfo

async def main():
    # single-module checks auto-detect scan kind (username / email / phone)
    gh = await engine.check(github, "johndoe")
    ph = await engine.check(numberinfo, "+12125550143")
    print(gh.to_json())
    print(ph.to_json())

    # category sweep with explicit safety config (stealth + SFW)
    cfg = ScanConfig(allow_loud=False, no_nsfw=True)
    dev_hits = await engine.check_category("dev", "johndoe", is_email=False, configs=cfg)
    phone_hits = await engine.check_all("+12125550143", kind="phone", configs=cfg)
    print(into_json([r for r in dev_hits + phone_hits if r.is_found()]))

asyncio.run(main())
```

---

## [09] // documentation

| guide | what's inside |
| :--- | :--- |
| [docs/FLAGS.md](docs/FLAGS.md) | complete CLI flag reference |
| [docs/CROSS_SCAN.md](docs/CROSS_SCAN.md) | pivot extraction, link/email classes, confidence scoring & sweep budgets |
| [docs/PROXIES.md](docs/PROXIES.md) | saved proxy pools, `doxxx proxy` subcommands, strategies (`smart`, `round-robin`, `random`) & Tor |
| [docs/PATTERNS.md](docs/PATTERNS.md) | character sets, length expansions & permutation performance tips |
| [docs/USAGE.md](docs/USAGE.md) | async Python library mode for username, email & phone scans |
| [docs/TRACK.md](docs/TRACK.md) | `doxxx-track` competitor price tracker CLI & library guide |
| [docs/EXAMPLES.md](docs/EXAMPLES.md) | sample terminal outputs, Hudson Rock logs, JSON & CSV formats |
| [CONTRIBUTING.md](CONTRIBUTING.md) | adding new modules, anti-false-positive rules & local CI gates (`ruff`, `mypy`, `pytest`) |

---

## [10] // upstream, license & scope

maintained by **[legit{biz} —research](https://research.legitbiz.xyz)** (`research@legitbiz.xyz` · [github.com/legitbizXYZ](https://github.com/legitbizXYZ) · PGP `fc45 75ea af41 cb13 d15d c722 b679 d4b2 be67 ec90`).
forked from [`kaifcodec/user-scanner`](https://github.com/kaifcodec/user-scanner) under the [MIT License](LICENSE).

> **scope & responsible use:** `doxxx` is built for self-auditing, defensive OSINT, incident response, and authorized security research. people-search phone modules deliberately report only listing presence, URLs, and official opt-out links — never listing contents — and never bypass anti-bot challenges. findings are leads, not verdicts; verify every hit before acting on it. you own the tool and everything you point it at.

```text
-- legit{biz} // legitbiz[research]
   take back your stack. own your data. quit feeding the machine.
```
