"""Smart proxy pool, health tracking, sticky per-module routing, and retry engine.

Keeps backward compatibility with the legacy ``ProxyManager`` / ``validate_proxies``
surface while adding:
- Support for provider proxy formats (URLs, ``host:port``, ``host:port:user:pass``)
- Credential masking everywhere proxies are logged or included in errors
- Latency-aware selection, per-proxy circuit breaker, and per-site block cooldowns
- Per-module sticky proxy binding via ``contextvars.ContextVar`` (so multi-step
  warmups and session cookies stay on one IP)
- Automatic retry-on-block/transport-error with proxy rotation across orchestrators
- Persistent saved proxy pool at ``~/.config/doxxx/proxies.txt`` (mode 0600)
"""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
from dataclasses import dataclass, field
import os
from pathlib import Path
import random
import re
import tempfile
import threading
import time
from typing import Awaitable, Callable, Iterable, List, Optional, Sequence
from urllib.parse import quote, urlsplit, urlunsplit

import httpx

TOR_DEFAULT_PROXY = "socks5h://127.0.0.1:9050"
PROXY_STRATEGIES = ("smart", "round-robin", "random")
PROXY_FETCH_PROTOCOLS = ("all", "http", "socks5", "socks4")
DEFAULT_VALIDATE_URL = "https://www.gstatic.com/generate_204"
DEFAULT_PROXIES_PATH = Path.home() / ".config" / "doxxx" / "proxies.txt"

# Public proxy-list feeds: (protocol_tag, feed_name, url)
PUBLIC_PROXY_FEEDS: tuple[tuple[str, str, str], ...] = (
    (
        "http",
        "proxyscrape-http",
        "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=5000&country=all&ssl=yes&anonymity=all",
    ),
    (
        "socks5",
        "proxyscrape-socks5",
        "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=socks5&timeout=5000&country=all",
    ),
    (
        "socks4",
        "proxyscrape-socks4",
        "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=socks4&timeout=5000&country=all",
    ),
    (
        "http",
        "speedx-http",
        "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    ),
    (
        "socks5",
        "speedx-socks5",
        "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt",
    ),
    (
        "socks4",
        "speedx-socks4",
        "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt",
    ),
    (
        "http",
        "monosans-http",
        "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    ),
    (
        "socks5",
        "monosans-socks5",
        "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
    ),
    (
        "socks4",
        "monosans-socks4",
        "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt",
    ),
)

_CREDENTIAL_URL_RE = re.compile(
    r"((?:https?|socks4a?|socks5h?)://)([^/\s:@]+(?::[^/\s@]*)?)@",
    re.IGNORECASE,
)

_BLOCK_KEYWORDS = (
    "403",
    "429",
    "too many requests",
    "rate limit",
    "cloudflare",
    "waf",
    "forbidden",
    "datadome",
    "captcha",
    "access denied",
    "blocked",
)

_TRANSPORT_KEYWORDS = (
    "timed out",
    "timeout",
    "proxy",
    "connecterror",
    "connecttimeout",
    "readtimeout",
    "connection refused",
    "connection reset",
    "connection closed",
    "remoteprotocolerror",
    "broken pipe",
    "unexpected eof",
    "eof occurred",
    "network is unreachable",
    "502",
    "503",
    "504",
    "curl: (7)",
    "curl: (28)",
    "curl: (35)",
    "curl: (52)",
    "curl: (56)",
)


def normalize_proxy(raw: str) -> Optional[str]:
    """Normalize a single proxy entry into a URL with an explicit scheme.

    Accepts:
    - Full URLs: ``http://``, ``https://``, ``socks4://``, ``socks4a://``,
      ``socks5://``, ``socks5h://`` (with or without ``user:pass@``)
    - Bare ``host:port`` or ``user:pass@host:port`` (defaults to ``http://``)
    - Provider 4-field format ``host:port:user:pass`` (defaults to ``http://``)
    - Empty lines and ``#`` comments return ``None``.
    """
    line = raw.strip()
    if not line or line.startswith("#"):
        return None

    # Strip inline comments separated by whitespace (e.g. "host:8080 # us-east")
    if " #" in line or "\t#" in line:
        line = re.split(r"\s+#", line, maxsplit=1)[0].strip()
        if not line:
            return None

    if any(ch.isspace() for ch in line):
        raise ValueError(f"Invalid proxy (contains whitespace): {mask_proxy(line)!r}")

    if "://" in line:
        return line

    # Check for provider host:port:user:pass format (password may contain '@' or ':')
    if not line.startswith("["):
        parts = line.split(":", 3)
        if (
            len(parts) == 4
            and parts[0]
            and "@" not in parts[0]
            and parts[1].isdigit()
            and "@" not in parts[2]
        ):
            port = int(parts[1])
            if 1 <= port <= 65535:
                host, _, user, password = parts
                user_q = quote(user, safe="%")
                pass_q = quote(password, safe="%")
                return f"http://{user_q}:{pass_q}@{host}:{port}"

    return "http://" + line


def parse_proxy_lines(lines: Iterable[str]) -> list[str]:
    """Normalize and deduplicate proxy entries while preserving order."""
    seen: set[str] = set()
    out: list[str] = []
    for raw in lines:
        norm = normalize_proxy(raw)
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def mask_proxy(proxy: str) -> str:
    """Mask any ``user:pass@`` credentials in a proxy URL."""
    if not proxy:
        return proxy
    try:
        parsed = urlsplit(proxy)
        if parsed.username is not None or parsed.password is not None:
            host = parsed.hostname or ""
            if ":" in host and not host.startswith("["):
                host = f"[{host}]"
            netloc = f"***@{host}"
            if parsed.port is not None:
                netloc = f"{netloc}:{parsed.port}"
            return urlunsplit((parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment))
    except ValueError:
        pass
    return _CREDENTIAL_URL_RE.sub(r"\1***@", proxy)


def sanitize_proxy_text(text: str) -> str:
    """Scrub proxy credentials from any log or exception message."""
    if not text or "@" not in text:
        return text
    return _CREDENTIAL_URL_RE.sub(r"\1***@", text)


def proxy_scheme(proxy: str) -> str:
    """Return the lowercase scheme of a proxy URL (e.g. ``http``, ``socks5h``)."""
    try:
        return (urlsplit(proxy).scheme or "http").lower()
    except ValueError:
        return "http"


@dataclass
class ProxyCheckResult:
    proxy: str
    ok: bool
    latency_ms: Optional[float] = None
    error_kind: str = "ok"
    detail: str = ""


@dataclass
class ProxyState:
    url: str
    latency_ms: Optional[float] = None
    successes: int = 0
    failures: int = 0
    blocks: int = 0
    consecutive_failures: int = 0
    quarantined_until: float = 0.0
    domain_cooldowns: dict[str, float] = field(default_factory=dict)
    blocked_sites: set[str] = field(default_factory=set)

    def is_quarantined(self, now: float) -> bool:
        return self.quarantined_until > now

    def is_site_cooled(self, site: Optional[str], now: float) -> bool:
        if not site:
            return False
        until = self.domain_cooldowns.get(site.lower(), 0.0)
        return until > now


@dataclass
class ProxyPoolStats:
    total: int
    healthy: int
    quarantined: int
    retries: int
    recovered: int
    direct_fallbacks: int
    successes: int
    failures: int
    blocks: int
    strategy: str


class ProxyManager:
    """Thread-safe smart proxy pool with rotation, health tracking, and cooldowns."""

    def __init__(
        self,
        proxy_file: Optional[str] = None,
        proxies: Optional[Sequence[str]] = None,
        *,
        strategy: str = "smart",
        failure_threshold: int = 3,
        cooldown_seconds: float = 60.0,
        domain_cooldown_seconds: float = 30.0,
        fallback_direct: bool = False,
        max_retries: Optional[int] = None,
    ):
        if strategy not in PROXY_STRATEGIES:
            raise ValueError(
                f"Invalid proxy strategy {strategy!r}; choose from {', '.join(PROXY_STRATEGIES)}"
            )
        self.proxies: list[str] = []
        self.current_index = 0
        self.lock = threading.Lock()
        self.strategy = strategy
        self.failure_threshold = max(1, int(failure_threshold))
        self.cooldown_seconds = max(1.0, float(cooldown_seconds))
        self.domain_cooldown_seconds = max(1.0, float(domain_cooldown_seconds))
        self.fallback_direct = bool(fallback_direct)
        self._states: dict[str, ProxyState] = {}
        self._retries = 0
        self._recovered = 0
        self._direct_fallbacks = 0

        if proxies is not None:
            self._load_proxies_from_list(proxies)
        elif proxy_file is not None:
            self._load_proxies(proxy_file)
        else:
            raise ValueError("Either proxy_file or proxies must be provided")

        if max_retries is None:
            self.max_retries = 2 if len(self.proxies) >= 2 else 1
        else:
            self.max_retries = max(0, int(max_retries))

    def _register_proxies(self, normalized: list[str]) -> None:
        self.proxies = normalized
        self._states = {url: ProxyState(url=url) for url in normalized}
        self.current_index = 0

    def _load_proxies_from_list(self, proxy_list: Sequence[str]) -> None:
        """Load proxies from a provided list. Keep explicit schemes, default to http:// when missing."""
        parsed = parse_proxy_lines(proxy_list)
        if not parsed:
            raise ValueError("No valid proxies found in list")
        self._register_proxies(parsed)

    def _load_proxies(self, proxy_file: str) -> None:
        """Load proxies from a text file. Keep explicit schemes, default to http:// when missing."""
        try:
            with open(proxy_file, "r", encoding="utf-8") as f:
                parsed = parse_proxy_lines(f)
            if not parsed:
                raise ValueError("No valid proxies found in file")
            self._register_proxies(parsed)
        except FileNotFoundError:
            raise FileNotFoundError(f"Proxy file not found: {proxy_file}")
        except ValueError:
            raise
        except Exception as e:
            raise Exception(f"Error loading proxies: {e}")

    def set_latencies(self, latencies: dict[str, float]) -> None:
        """Attach measured RTTs (ms) and sort proxies fastest-first for smart selection."""
        with self.lock:
            for url, ms in latencies.items():
                state = self._states.get(url)
                if state is not None:
                    state.latency_ms = ms
            if self.strategy == "smart":
                self.proxies.sort(
                    key=lambda u: (
                        self._states[u].latency_ms is None,
                        self._states[u].latency_ms if self._states[u].latency_ms is not None else float("inf"),
                    )
                )
                self.current_index = 0

    def _pick_from_candidates_locked(self, candidates: list[str]) -> str:
        if not candidates:
            raise IndexError("No proxy candidates")
        if self.strategy == "random":
            return random.choice(candidates)

        # Round-robin pointer over self.proxies so fresh pools stay strictly deterministic
        # and smart pools naturally spread load across the fastest healthy proxies.
        n = len(self.proxies)
        candidate_set = set(candidates)

        if self.strategy == "smart":
            # If we have latency measurements on multiple healthy candidates, prefer the
            # faster half (or top pool) while still rotating through them so no single
            # proxy gets hammered into a 429.
            measured: list[tuple[float, str]] = []
            for u in candidates:
                ms = self._states[u].latency_ms
                if ms is not None:
                    measured.append((ms, u))
            if len(measured) >= 4:
                measured.sort(key=lambda item: item[0])
                cutoff = max(2, (len(measured) + 1) // 2)
                fast_set = {u for _, u in measured[:cutoff]}
                # Occasionally (1 in 5) probe slower healthy proxies to keep stats fresh
                if self.current_index % 5 != 4:
                    candidate_set = fast_set

        for offset in range(n):
            idx = (self.current_index + offset) % n
            url = self.proxies[idx]
            if url in candidate_set:
                self.current_index = (idx + 1) % n
                return url

        return candidates[0]

    def acquire(
        self,
        site: Optional[str] = None,
        exclude: Optional[set[str]] = None,
    ) -> Optional[str]:
        """Select the best available proxy, honoring quarantines, site cooldowns, and exclusions."""
        if not self.proxies:
            return None

        excluded = exclude or set()
        now = time.monotonic()

        with self.lock:
            remaining = [u for u in self.proxies if u not in excluded]
            if not remaining:
                return None

            # Tier 1: neither quarantined nor cooled down for this site
            healthy = [
                u
                for u in remaining
                if not self._states[u].is_quarantined(now)
                and not self._states[u].is_site_cooled(site, now)
            ]
            if healthy:
                return self._pick_from_candidates_locked(healthy)

            # Tier 2: not quarantined, only site-cooled (pick soonest-expiring site cooldown)
            not_quarantined = [
                u for u in remaining if not self._states[u].is_quarantined(now)
            ]
            if not_quarantined:
                site_key = (site or "").lower()
                not_quarantined.sort(
                    key=lambda u: self._states[u].domain_cooldowns.get(site_key, 0.0)
                )
                return not_quarantined[0]

            # Tier 3: every non-excluded proxy is quarantined.
            # If caller wants direct fallback, signal exhaustion so caller can fall back;
            # otherwise pick the proxy whose quarantine expires soonest.
            if self.fallback_direct:
                return None
            remaining.sort(key=lambda u: self._states[u].quarantined_until)
            return remaining[0]

    def get_next_proxy(self) -> Optional[str]:
        """Get the next proxy in rotation (health-aware, deterministic round-robin when fresh)."""
        return self.acquire()

    def get_random_proxy(self) -> Optional[str]:
        """Get a random healthy proxy from the list."""
        if not self.proxies:
            return None
        now = time.monotonic()
        with self.lock:
            healthy = [u for u in self.proxies if not self._states[u].is_quarantined(now)]
            pool = healthy or self.proxies
            return random.choice(pool)

    def record_success(
        self,
        proxy: str,
        *,
        latency_ms: Optional[float] = None,
        site: Optional[str] = None,
    ) -> None:
        with self.lock:
            state = self._states.get(proxy)
            if state is None:
                return
            state.successes += 1
            state.consecutive_failures = 0
            state.quarantined_until = 0.0
            if site:
                state.domain_cooldowns.pop(site.lower(), None)
            if latency_ms is not None and latency_ms >= 0:
                if state.latency_ms is None:
                    state.latency_ms = latency_ms
                else:
                    # Exponential moving average keeps recent responsiveness fresh
                    state.latency_ms = state.latency_ms * 0.7 + latency_ms * 0.3

    def record_failure(
        self,
        proxy: str,
        *,
        site: Optional[str] = None,
        is_block: bool = False,
    ) -> None:
        now = time.monotonic()
        with self.lock:
            state = self._states.get(proxy)
            if state is None:
                return
            if is_block:
                state.blocks += 1
                if site:
                    site_key = site.lower()
                    state.domain_cooldowns[site_key] = now + self.domain_cooldown_seconds
                    state.blocked_sites.add(site_key)
                # If a proxy is getting blocked across many distinct sites with zero
                # successes, it's likely a burned IP — quarantine it temporarily.
                if state.successes == 0 and len(state.blocked_sites) >= max(5, self.failure_threshold + 2):
                    state.quarantined_until = now + self.cooldown_seconds
            else:
                state.failures += 1
                state.consecutive_failures += 1
                if state.consecutive_failures >= self.failure_threshold:
                    state.quarantined_until = now + self.cooldown_seconds

    def record_retry_attempt(self) -> None:
        with self.lock:
            self._retries += 1

    def record_retry_recovered(self) -> None:
        with self.lock:
            self._recovered += 1

    def record_direct_fallback(self) -> None:
        with self.lock:
            self._direct_fallbacks += 1

    def stats(self) -> ProxyPoolStats:
        now = time.monotonic()
        with self.lock:
            quarantined = sum(1 for s in self._states.values() if s.is_quarantined(now))
            total = len(self.proxies)
            return ProxyPoolStats(
                total=total,
                healthy=total - quarantined,
                quarantined=quarantined,
                retries=self._retries,
                recovered=self._recovered,
                direct_fallbacks=self._direct_fallbacks,
                successes=sum(s.successes for s in self._states.values()),
                failures=sum(s.failures for s in self._states.values()),
                blocks=sum(s.blocks for s in self._states.values()),
                strategy=self.strategy,
            )

    def count(self) -> int:
        """Return the number of loaded proxies."""
        return len(self.proxies)


# Global proxy manager + per-module sticky ContextVar binding
_proxy_manager: Optional[ProxyManager] = None
_bound_proxy: contextvars.ContextVar[tuple[bool, Optional[str]]] = contextvars.ContextVar(
    "doxxx_bound_proxy", default=(False, None)
)


@contextlib.contextmanager
def bind_proxy(proxy: Optional[str]):
    """Bind a sticky proxy (or explicit ``None`` for direct) for the current execution context."""
    token = _bound_proxy.set((True, proxy))
    try:
        yield proxy
    finally:
        _bound_proxy.reset(token)


def set_proxy_manager(
    proxy_file: Optional[str] = None,
    proxies: Optional[Sequence[str]] = None,
    *,
    strategy: str = "smart",
    failure_threshold: int = 3,
    cooldown_seconds: float = 60.0,
    domain_cooldown_seconds: float = 30.0,
    fallback_direct: bool = False,
    max_retries: Optional[int] = None,
    latencies: Optional[dict[str, float]] = None,
) -> Optional[ProxyManager]:
    """Initialize (or clear) the global proxy manager."""
    global _proxy_manager
    if proxy_file or proxies is not None:
        manager = ProxyManager(
            proxy_file=proxy_file,
            proxies=proxies,
            strategy=strategy,
            failure_threshold=failure_threshold,
            cooldown_seconds=cooldown_seconds,
            domain_cooldown_seconds=domain_cooldown_seconds,
            fallback_direct=fallback_direct,
            max_retries=max_retries,
        )
        if latencies:
            manager.set_latencies(latencies)
        _proxy_manager = manager
    else:
        _proxy_manager = None
    return _proxy_manager


def get_proxy_manager() -> Optional[ProxyManager]:
    """Return the active global ``ProxyManager``, if configured."""
    return _proxy_manager


def get_proxy() -> Optional[str]:
    """Return the sticky proxy for the current module attempt, or the next proxy from the pool."""
    is_bound, bound_val = _bound_proxy.get()
    if is_bound:
        return bound_val
    if _proxy_manager:
        return _proxy_manager.get_next_proxy()
    return None


def get_proxy_count() -> int:
    """Get the count of loaded proxies."""
    if _proxy_manager:
        return _proxy_manager.count()
    return 0


def _classify_proxy_error(exc: Exception) -> tuple[str, str]:
    msg = sanitize_proxy_text(str(exc))
    low = msg.lower()
    if isinstance(exc, httpx.TimeoutException) or "timed out" in low or "timeout" in low:
        return "timeout", "timed out"
    if "407" in low or "proxy authentication" in low or "auth" in low:
        return "auth", "proxy auth failed (407)"
    if "ssl" in low or "tls" in low or "certificate" in low:
        return "tls", "TLS handshake failed"
    if "refused" in low or "405" in low or "tunnel" in low or "connect" in low:
        return "refused", "connection refused / cannot tunnel TLS"
    return "error", msg[:80] or exc.__class__.__name__


async def _validate_proxy_detailed_async(
    proxy: str, timeout: float, test_url: str = DEFAULT_VALIDATE_URL
) -> ProxyCheckResult:
    started = time.perf_counter()

    async def _probe():
        async with httpx.AsyncClient(proxy=proxy, timeout=timeout) as client:
            # HTTPS with certificate verification (httpx default), so the
            # proxy has to tunnel TLS end to end instead of forging a reply.
            return await client.get(test_url)

    try:
        # Hard wall-clock ceiling prevents slow/tarpit SOCKS5 or TLS handshakes
        # from stalling validation beyond the configured timeout.
        response = await asyncio.wait_for(_probe(), timeout=float(timeout) + 1.5)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        if response.status_code in (200, 204):
            return ProxyCheckResult(proxy=proxy, ok=True, latency_ms=elapsed_ms)
        if response.status_code == 407:
            return ProxyCheckResult(
                proxy=proxy,
                ok=False,
                latency_ms=elapsed_ms,
                error_kind="auth",
                detail="HTTP 407 Proxy Authentication Required",
            )
        return ProxyCheckResult(
            proxy=proxy,
            ok=False,
            latency_ms=elapsed_ms,
            error_kind="http_error",
            detail=f"HTTP {response.status_code}",
        )
    except (asyncio.TimeoutError, httpx.TimeoutException):
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        return ProxyCheckResult(
            proxy=proxy, ok=False, latency_ms=elapsed_ms, error_kind="timeout", detail="timed out"
        )
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        kind, detail = _classify_proxy_error(exc)
        return ProxyCheckResult(
            proxy=proxy, ok=False, latency_ms=elapsed_ms, error_kind=kind, detail=detail
        )


async def _validate_proxies_detailed_batch(
    proxy_list: Sequence[str],
    timeout: float,
    max_workers: int,
    on_result: Optional[Callable[[ProxyCheckResult], None]] = None,
) -> list[ProxyCheckResult]:
    if not proxy_list:
        return []
    sem = asyncio.Semaphore(max(1, max_workers))
    results: list[Optional[ProxyCheckResult]] = [None] * len(proxy_list)

    async def _worker(idx: int, proxy: str):
        async with sem:
            res = await _validate_proxy_detailed_async(proxy, timeout)
            results[idx] = res
            if on_result is not None:
                on_result(res)

    await asyncio.gather(*(_worker(i, p) for i, p in enumerate(proxy_list)))
    return [r for r in results if r is not None]


def validate_proxies_detailed(
    proxy_list: Sequence[str],
    timeout: float = 5,
    max_workers: int = 50,
    on_result: Optional[Callable[[ProxyCheckResult], None]] = None,
) -> list[ProxyCheckResult]:
    """Validate proxies concurrently and return latency + failure diagnostics for each."""
    if not proxy_list:
        return []
    return asyncio.run(
        _validate_proxies_detailed_batch(
            proxy_list, timeout=timeout, max_workers=max_workers, on_result=on_result
        )
    )


def validate_proxies(
    proxy_list: Sequence[str], timeout: float = 5, max_workers: int = 50
) -> List[str]:
    """Return the proxies that can reach https://www.gstatic.com/generate_204.

    This only checks that a proxy is reachable and tunnels TLS. It says
    nothing about whether the proxy is trustworthy.
    """
    detailed = validate_proxies_detailed(proxy_list, timeout=timeout, max_workers=max_workers)
    return [r.proxy for r in detailed if r.ok]


def classify_retryable_error(reason: object) -> tuple[bool, bool]:
    """Classify an error reason into ``(should_retry, is_block)``."""
    text = str(reason or "").lower()
    if not text:
        return False, False
    if "has no validate_ function" in text:
        return False, False
    if any(kw in text for kw in _BLOCK_KEYWORDS):
        return True, True
    if any(kw in text for kw in _TRANSPORT_KEYWORDS):
        return True, False
    return False, False


async def run_with_proxy_retry(
    site_name: str,
    execute_once: Callable[[], Awaitable],
):
    """Run an async module check with sticky proxy binding and automatic retry rotation.

    When no ``ProxyManager`` is configured, runs ``execute_once`` directly with zero
    overhead. When a ``ProxyManager`` is active:
    - Acquires a healthy proxy and binds it via ``bind_proxy`` so every HTTP call
      inside the module uses the same exit IP.
    - Records success/latency or failure/block cooldown on the pool.
    - On retryable block/transport errors, rotates to a different proxy up to
      ``manager.max_retries`` times (or falls back to direct if ``fallback_direct``
      is enabled).
    """
    manager = get_proxy_manager()
    if manager is None:
        return await execute_once()

    from doxxx.core.result import Status

    tried: set[str] = set()
    tried_direct = False
    max_attempts = 1 + manager.max_retries
    last_result = None

    for attempt in range(max_attempts):
        proxy = manager.acquire(site=site_name, exclude=tried)
        using_direct = False

        if proxy is None:
            if manager.fallback_direct and not tried_direct:
                using_direct = True
                tried_direct = True
                manager.record_direct_fallback()
            elif attempt == 0:
                # Single-proxy edge case where all proxies are quarantined without fallback
                proxy = manager.get_next_proxy()
                if proxy is None:
                    return await execute_once()
            else:
                # Pool has only 1 proxy? Allow retrying the same proxy once if max_retries > 0
                # (useful for rotating residential gateway endpoints or transient Tor hiccups).
                if manager.count() == 1 and manager.proxies[0] in tried:
                    proxy = manager.proxies[0]
                else:
                    break

        if attempt > 0:
            manager.record_retry_attempt()

        started = time.perf_counter()
        with bind_proxy(None if using_direct else proxy):
            result = await execute_once()
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        last_result = result

        if result.status != Status.ERROR:
            if proxy is not None and not using_direct:
                manager.record_success(proxy, latency_ms=elapsed_ms, site=site_name)
            if attempt > 0 and result.status in (Status.TAKEN, Status.AVAILABLE):
                manager.record_retry_recovered()
            return result

        # Sanitize any leaked proxy credentials from error reasons
        if result.reason is not None:
            cleaned = sanitize_proxy_text(str(result.reason))
            if cleaned != str(result.reason):
                result.reason = cleaned

        should_retry, is_block = classify_retryable_error(result.reason)
        if proxy is not None and not using_direct:
            tried.add(proxy)
            if should_retry:
                manager.record_failure(proxy, site=site_name, is_block=is_block)

        if not should_retry:
            return result

    return last_result


# ---------------------------------------------------------------------------
# Persistent saved proxy pool (~/.config/doxxx/proxies.txt)
# ---------------------------------------------------------------------------

def get_saved_proxies_path(path: Optional[str | Path] = None) -> Path:
    if path is not None:
        return Path(path)
    env = os.environ.get("DOXX_PROXIES_FILE")
    if env:
        return Path(env)
    return DEFAULT_PROXIES_PATH


def load_saved_proxies(path: Optional[str | Path] = None) -> list[str]:
    p = get_saved_proxies_path(path)
    if not p.exists():
        return []
    return parse_proxy_lines(p.read_text(encoding="utf-8").splitlines())


def save_proxies(proxies: Sequence[str], path: Optional[str | Path] = None) -> Path:
    p = get_saved_proxies_path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    cleaned = parse_proxy_lines(proxies)
    content = "\n".join(cleaned) + ("\n" if cleaned else "")
    fd, tmp_name = tempfile.mkstemp(dir=str(p.parent), prefix=".proxies.", suffix=".tmp")
    try:
        os.chmod(tmp_name, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.replace(tmp_name, p)
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass
    except Exception:
        if os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise
    return p


def add_saved_proxies(
    entries: Sequence[str], path: Optional[str | Path] = None
) -> tuple[int, int]:
    """Add proxy strings or paths to proxy files into the saved pool.

    Returns ``(added_count, total_count)``.
    """
    existing = load_saved_proxies(path)
    raw_lines: list[str] = []
    for entry in entries:
        candidate = Path(entry)
        if candidate.is_file():
            raw_lines.extend(candidate.read_text(encoding="utf-8").splitlines())
        else:
            raw_lines.extend(part.strip() for part in entry.split(",") if part.strip())

    incoming = parse_proxy_lines(raw_lines)
    merged = parse_proxy_lines([*existing, *incoming])
    added = len(merged) - len(existing)
    save_proxies(merged, path=path)
    return added, len(merged)


def clear_saved_proxies(path: Optional[str | Path] = None) -> int:
    p = get_saved_proxies_path(path)
    existing = load_saved_proxies(p)
    if p.exists():
        p.unlink()
    return len(existing)


# ---------------------------------------------------------------------------
# Public proxy feed fetcher (best-effort starter pool, validated before use)
# ---------------------------------------------------------------------------

@dataclass
class ProxyFetchReport:
    candidates: list[str]
    total_fetched: int
    feeds_ok: int
    feeds_total: int
    feed_errors: dict[str, str] = field(default_factory=dict)


def _prefix_protocol(raw: str, protocol: str) -> Optional[str]:
    line = raw.strip()
    if not line or line.startswith("#") or any(ch.isspace() for ch in line):
        return None
    if "://" in line:
        return line
    scheme = "socks5" if protocol == "socks5" else ("socks4" if protocol == "socks4" else "http")
    return f"{scheme}://{line}"


async def _fetch_public_proxies_async(
    *,
    protocol: str = "all",
    sample: int = 150,
    timeout: float = 10.0,
    feeds: Optional[Sequence[tuple[str, str, str]]] = None,
) -> ProxyFetchReport:
    if protocol not in PROXY_FETCH_PROTOCOLS:
        raise ValueError(
            f"Invalid protocol {protocol!r}; choose from {', '.join(PROXY_FETCH_PROTOCOLS)}"
        )

    source_feeds = feeds if feeds is not None else PUBLIC_PROXY_FEEDS
    if protocol == "all":
        selected = [f for f in source_feeds if f[0] in ("http", "socks5")]
    else:
        selected = [f for f in source_feeds if f[0] == protocol]

    seen: set[str] = set()
    per_feed: list[list[str]] = []
    feeds_ok = 0
    feed_errors: dict[str, str] = {}

    async with httpx.AsyncClient(
        proxy=None,
        timeout=timeout,
        follow_redirects=True,
        headers={"User-Agent": "doxxx-proxy-fetch/1.0"},
    ) as client:
        async def _pull(proto: str, name: str, url: str):
            try:
                resp = await client.get(url)
                if resp.status_code != 200:
                    return proto, name, None, f"HTTP {resp.status_code}"
                return proto, name, resp.text, None
            except Exception as exc:
                return proto, name, None, sanitize_proxy_text(str(exc)) or exc.__class__.__name__

        pulled = await asyncio.gather(*(_pull(p, n, u) for p, n, u in selected))

    for proto, name, body, err in pulled:
        if err is not None or body is None:
            feed_errors[name] = err or "empty response"
            continue
        feeds_ok += 1
        bucket: list[str] = []
        for line in body.splitlines():
            url = _prefix_protocol(line, proto)
            if url and url not in seen:
                seen.add(url)
                bucket.append(url)
        if bucket:
            random.shuffle(bucket)
            per_feed.append(bucket)

    # Interleave buckets round-robin so smaller pre-checked feeds (e.g. ProxyScrape,
    # Monosans) aren't drowned out by huge stale lists when taking a sample.
    interleaved: list[str] = []
    if per_feed:
        max_len = max(len(b) for b in per_feed)
        for i in range(max_len):
            for bucket in per_feed:
                if i < len(bucket):
                    interleaved.append(bucket[i])

    total_fetched = len(interleaved)
    candidates = interleaved[:sample] if sample > 0 else interleaved

    return ProxyFetchReport(
        candidates=candidates,
        total_fetched=total_fetched,
        feeds_ok=feeds_ok,
        feeds_total=len(selected),
        feed_errors=feed_errors,
    )


def fetch_public_proxies(
    *,
    protocol: str = "all",
    sample: int = 150,
    timeout: float = 10.0,
    feeds: Optional[Sequence[tuple[str, str, str]]] = None,
) -> ProxyFetchReport:
    """Fetch candidate proxies from public feeds (must still be TLS-validated before use)."""
    return asyncio.run(
        _fetch_public_proxies_async(
            protocol=protocol, sample=sample, timeout=timeout, feeds=feeds
        )
    )
