# Proxy & Network Guide

`doxxx` routes username, email, and phone scans through a health-aware proxy pool with sticky per-module routing, automatic retry-on-block rotation, circuit breaking, and credential masking.

---

## Managing a Saved Proxy Pool (`doxxx proxy`)

Your saved pool lives at `~/.config/doxxx/proxies.txt` (written atomically with `0600` permissions; override path via `DOXX_PROXIES_FILE`).

### 1. Import your own proxies (recommended for reliability & OPSEC)

Supported line formats (inline `# comments` and duplicates are handled automatically):

```text
# Standard URLs
http://1.2.3.4:8080
https://proxy.example.com:443
socks5h://user:pass@5.6.7.8:1080
socks4://9.10.11.12:1080

# Bare host:port (defaults to http://)
1.2.3.4:8080

# Provider 4-field format (host:port:user:pass -> http://user:pass@host:port)
1.2.3.4:8080:alice:my@pass:word
```

Import, test, and prune in one command:

```bash
doxxx proxy add proxies.txt --test --prune
doxxx proxy add 1.2.3.4:8080:user:pass socks5h://127.0.0.1:9050
```

### 2. Fetch a public starter pool (`doxxx proxy fetch`)

If you don't have a proxy list handy and want a quick pool for rate-limit workarounds:

```bash
doxxx proxy fetch                                   # fetch http + socks5, validate 150, keep fastest 25
doxxx proxy fetch --protocol socks5 --limit 15      # SOCKS5 only
doxxx proxy fetch --sample 250 --limit 30 --replace # replace existing saved pool
doxxx proxy fetch --no-save                         # preview working proxies without saving
```

Every candidate is checked with a real HTTPS TLS tunnel (`https://www.gstatic.com/generate_204`) so dead proxies and plaintext-forging proxies are rejected.

> **Security note:** Public proxies are untrusted and short-lived. Use them only for non-sensitive rate-limit workarounds—never for sensitive OPSEC targets. Use `--tor` or a private/residential provider when privacy matters.

### 3. Inspect, test, and maintain the pool

```bash
doxxx proxy list                                    # Research Noir table (credentials masked)
doxxx proxy test                                    # latency + failure breakdown
doxxx proxy test --prune                            # drop dead proxies & sort fastest-first
doxxx proxy test -P other_proxies.txt               # test a standalone file without modifying saved pool
doxxx proxy remove 3                                # remove by 1-based index or host substring
doxxx proxy clear                                   # clear saved pool
```

---

## Scanning with Proxies

All proxy flags work across username (`-u` / `-uf`), email (`-e` / `-ef`), phone (`-ph` / `-pf`), and positional targets:

```bash
# Use saved pool (~/.config/doxxx/proxies.txt)
doxxx -u johndoe --use-proxies

# Use a proxy file and validate before scanning
doxxx -e johndoe@gmail.com -P proxies.txt --validate-proxies

# Inline single or multiple proxies
doxxx -u johndoe --proxy socks5h://127.0.0.1:9050
doxxx -u johndoe --proxy 1.2.3.4:8080 --proxy 5.6.7.8:8080

# Local Tor shorthand (socks5h://127.0.0.1:9050, fail-closed)
doxxx -u johndoe --tor

# Phone scan with saved pool & up to 3 retry rotations
doxxx -ph +15551234567 --use-proxies --proxy-retries 3
```

---

## Runtime Options

| Flag | Default | Purpose |
|---|---|---|
| `--use-proxies` | off | Load proxies from `~/.config/doxxx/proxies.txt` |
| `--proxy URL` | — | Inline proxy URL or `host:port[:user:pass]` (repeatable / comma-separated) |
| `-P, --proxy-file FILE` | — | Load proxies from a file |
| `--tor` | off | Shorthand for `--proxy socks5h://127.0.0.1:9050` |
| `--validate-proxies` | off | TLS-validate proxies before scanning, drop dead ones, sort fastest-first |
| `--proxy-retries N` | `2` (pool) / `1` (single) | Automatic retry rotations per module on `403`/`429`/timeout (`0`–`5`) |
| `--proxy-strategy` | `smart` | `smart` (latency-aware + cooldowns), `round-robin`, or `random` |
| `--proxy-fallback` | off (fail-closed) | Allow falling back to direct IP if every proxy fails for a module |

---

## How Reliability & Privacy Work Under the Hood

1. **Sticky per-module binding (`ContextVar`):** Each module attempt is bound to one proxy across `httpx` and `curl_cffi` sessions (including worker threads), so CSRF warmups and session cookies stay on one exit IP.
2. **Automatic retry + rotation:** Retryable blocks (`403`, `429`, Cloudflare/WAF/DataDome/bot challenges) and transport errors (timeouts, resets, `502/503/504`) automatically rotate to another healthy proxy. Non-network errors (e.g. schema bugs, invalid targets) are never retried.
3. **Circuit breaker & per-site cooldown:**
   - 3 consecutive transport failures quarantine a proxy for 60s (cleared automatically on recovery).
   - A site block cools down `(proxy, site)` for 30s so that proxy can keep scanning other sites.
   - A proxy blocked on 5+ distinct sites with zero successes is temporarily quarantined as a burned IP.
4. **Fail-closed by default:** When proxies are enabled, `doxxx` will never silently send a request from your real IP unless you explicitly pass `--proxy-fallback`.
5. **Credential masking:** Any `user:pass@` in proxy URLs is masked to `***@host:port` across tables, status lines, and humanized error messages.
