"""Comprehensive tests for doxxx smart proxy pool, retry rotation, and proxy CLI UX."""

from __future__ import annotations

import os
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from doxxx.cli.proxy_cli import configure_scan_proxies, run_proxy_subcommand
from doxxx.cli.tips import print_proxy_summary
from doxxx.core import email_orchestrator, limits, orchestrator, phone_orchestrator
from doxxx.core.helpers import ScanConfig
from doxxx.core.proxy import (
    TOR_DEFAULT_PROXY,
    ProxyCheckResult,
    ProxyFetchReport,
    ProxyManager,
    add_saved_proxies,
    bind_proxy,
    classify_retryable_error,
    clear_saved_proxies,
    fetch_public_proxies,
    get_proxy,
    get_proxy_manager,
    load_saved_proxies,
    mask_proxy,
    normalize_proxy,
    parse_proxy_lines,
    sanitize_proxy_text,
    save_proxies,
    set_proxy_manager,
    validate_proxies_detailed,
)
from doxxx.core.result import Result, Status, humanize_exception


@pytest.fixture(autouse=True)
def _reset_proxy_manager():
    set_proxy_manager(None)
    yield
    set_proxy_manager(None)


# ---------------------------------------------------------------------------
# Parsing & Credential Masking
# ---------------------------------------------------------------------------

def test_normalize_proxy_formats():
    assert normalize_proxy("") is None
    assert normalize_proxy("   # comment only") is None
    assert normalize_proxy("1.2.3.4:8080") == "http://1.2.3.4:8080"
    assert normalize_proxy("1.2.3.4:8080 # us-east") == "http://1.2.3.4:8080"
    assert normalize_proxy("socks5h://127.0.0.1:9050") == "socks5h://127.0.0.1:9050"
    assert normalize_proxy("alice:secret@1.2.3.4:8080") == "http://alice:secret@1.2.3.4:8080"
    assert (
        normalize_proxy("1.2.3.4:8080:alice:p@ss/word")
        == "http://alice:p%40ss%2Fword@1.2.3.4:8080"
    )
    assert normalize_proxy("[::1]:8080") == "http://[::1]:8080"


def test_normalize_proxy_rejects_internal_whitespace():
    with pytest.raises(ValueError, match="whitespace"):
        normalize_proxy("http://1.2.3.4:8080 extra")


def test_parse_proxy_lines_deduplicates_preserving_order():
    parsed = parse_proxy_lines(
        [
            "# header",
            "1.2.3.4:8080",
            "http://1.2.3.4:8080",
            "socks5://5.6.7.8:1080",
            "1.2.3.4:8080:user:pass",
            "",
        ]
    )
    assert parsed == [
        "http://1.2.3.4:8080",
        "socks5://5.6.7.8:1080",
        "http://user:pass@1.2.3.4:8080",
    ]


def test_mask_and_sanitize_proxy_credentials():
    assert mask_proxy("http://alice:supersecret@1.2.3.4:8080") == "http://***@1.2.3.4:8080"
    assert mask_proxy("socks5h://user:pw@[::1]:9050") == "socks5h://***@[::1]:9050"
    assert mask_proxy("http://1.2.3.4:8080") == "http://1.2.3.4:8080"

    leaked = "ConnectError via http://alice:s3cret@10.0.0.1:8080 and socks5://bob:pw@10.0.0.2:1080"
    cleaned = sanitize_proxy_text(leaked)
    assert "s3cret" not in cleaned
    assert "bob:pw" not in cleaned
    assert "http://***@10.0.0.1:8080" in cleaned
    assert "socks5://***@10.0.0.2:1080" in cleaned

    exc = RuntimeError("Failed tunnel http://alice:topsecret@1.2.3.4:8080")
    assert "topsecret" not in humanize_exception(exc)
    assert "http://***@1.2.3.4:8080" in humanize_exception(exc)


# ---------------------------------------------------------------------------
# ProxyManager: Circuit Breaker, Domain Cooldown, Latency, Strategies
# ---------------------------------------------------------------------------

def test_proxy_manager_circuit_breaker_quarantines_dead_proxy():
    mgr = ProxyManager(
        proxies=["http://dead:8080", "http://good:8080"],
        failure_threshold=2,
        cooldown_seconds=60.0,
    )
    mgr.record_failure("http://dead:8080", is_block=False)
    assert mgr.stats().quarantined == 0
    mgr.record_failure("http://dead:8080", is_block=False)
    assert mgr.stats().quarantined == 1

    # Should consistently choose the healthy proxy while dead is quarantined
    for _ in range(5):
        assert mgr.acquire() == "http://good:8080"

    # A recorded success un-quarantines the proxy immediately
    mgr.record_success("http://dead:8080", latency_ms=120.0)
    assert mgr.stats().quarantined == 0


def test_proxy_manager_domain_cooldown_is_scoped_per_site():
    mgr = ProxyManager(
        proxies=["http://p1:8080", "http://p2:8080"],
        domain_cooldown_seconds=60.0,
    )
    mgr.record_failure("http://p1:8080", site="instagram", is_block=True)

    # Not quarantined globally
    assert mgr.stats().quarantined == 0
    # For instagram, p2 is preferred over cooled p1
    assert mgr.acquire(site="instagram") == "http://p2:8080"
    # For github, p1 is still eligible
    chosen_github = {mgr.acquire(site="github") for _ in range(4)}
    assert "http://p1:8080" in chosen_github


def test_proxy_manager_burned_ip_quarantined_after_many_distinct_blocks():
    mgr = ProxyManager(
        proxies=["http://burned:8080", "http://clean:8080"],
        failure_threshold=3,
        cooldown_seconds=60.0,
    )
    for site in ("s1", "s2", "s3", "s4", "s5"):
        mgr.record_failure("http://burned:8080", site=site, is_block=True)
    assert mgr.stats().quarantined == 1
    assert mgr.acquire(site="s6") == "http://clean:8080"


def test_proxy_manager_set_latencies_sorts_fastest_first():
    mgr = ProxyManager(
        proxies=["http://slow:8080", "http://fast:8080", "http://mid:8080"],
        strategy="smart",
    )
    mgr.set_latencies({"http://slow:8080": 1200.0, "http://fast:8080": 80.0, "http://mid:8080": 350.0})
    assert mgr.proxies == ["http://fast:8080", "http://mid:8080", "http://slow:8080"]
    assert mgr.acquire() == "http://fast:8080"


def test_proxy_manager_invalid_strategy_raises():
    with pytest.raises(ValueError, match="Invalid proxy strategy"):
        ProxyManager(proxies=["http://p1:8080"], strategy="bogus")


def test_bind_proxy_contextvar_overrides_pool_and_resets():
    set_proxy_manager(proxies=["http://p1:8080", "http://p2:8080"])
    with bind_proxy("http://sticky:8080"):
        assert get_proxy() == "http://sticky:8080"
        assert get_proxy() == "http://sticky:8080"
    with bind_proxy(None):
        assert get_proxy() is None
    assert get_proxy() in ("http://p1:8080", "http://p2:8080")


# ---------------------------------------------------------------------------
# Orchestrator Integration: Sticky Routing & Retry-on-Block Rotation
# ---------------------------------------------------------------------------

def _make_module(name: str, func) -> ModuleType:
    mod = ModuleType(f"doxxx.user_scan.social.{name}")
    setattr(mod, f"validate_{name}", func)
    return mod


def test_user_orchestrator_sticky_proxy_in_threadpool():
    """Sync module in ThreadPoolExecutor sees the same sticky proxy across multiple calls."""
    set_proxy_manager(proxies=["http://p1:8080", "http://p2:8080", "http://p3:8080"])
    seen_inside: list[str | None] = []

    def validate_sticky(username: str) -> Result:
        seen_inside.append(get_proxy())
        seen_inside.append(get_proxy())
        seen_inside.append(get_proxy())
        return Result.taken(url=f"https://example.com/{username}")

    mod = _make_module("sticky", validate_sticky)
    results = orchestrator.run_user_module(mod, "alice", ScanConfig())
    assert len(results) == 1
    assert results[0].status == Status.TAKEN
    assert len(seen_inside) == 3
    assert len(set(seen_inside)) == 1
    assert seen_inside[0] is not None


def test_user_orchestrator_rotates_proxy_and_recovers_from_403():
    """Module hitting 403 on p1 retries on p2 and recovers."""
    mgr = set_proxy_manager(
        proxies=["http://p1:8080", "http://p2:8080"],
        max_retries=2,
    )
    assert mgr is not None
    attempts: list[str | None] = []

    def validate_blocked(username: str) -> Result:
        p = get_proxy()
        attempts.append(p)
        if p == "http://p1:8080":
            return Result.error("[403] Cloudflare protection block")
        return Result.taken(url=f"https://example.com/{username}")

    mod = _make_module("blocked", validate_blocked)
    results = orchestrator.run_user_module(mod, "alice", ScanConfig())
    assert len(results) == 1
    assert results[0].status == Status.TAKEN
    assert attempts == ["http://p1:8080", "http://p2:8080"]
    stats = mgr.stats()
    assert stats.retries == 1
    assert stats.recovered == 1
    assert stats.blocks == 1


def test_email_orchestrator_rotates_and_recovers_async_module():
    mgr = set_proxy_manager(
        proxies=["http://p1:8080", "http://p2:8080"],
        max_retries=2,
    )
    assert mgr is not None
    attempts: list[str | None] = []

    async def validate_flaky(email: str) -> Result:
        p = get_proxy()
        attempts.append(p)
        if p == "http://p1:8080":
            return Result.error("HTTP 429 Too Many Requests")
        return Result.available()

    mod = _make_module("flaky", validate_flaky)
    results = email_orchestrator.run_email_module_batch(mod, "a@b.com", ScanConfig())
    assert len(results) == 1
    assert results[0].status == Status.AVAILABLE
    assert attempts == ["http://p1:8080", "http://p2:8080"]
    assert mgr.stats().recovered == 1


def test_retry_does_not_leak_direct_ip_when_fail_closed():
    mgr = set_proxy_manager(
        proxies=["http://p1:8080", "http://p2:8080"],
        fallback_direct=False,
        max_retries=3,
    )
    assert mgr is not None
    attempts: list[str | None] = []

    def validate_always_blocked(username: str) -> Result:
        attempts.append(get_proxy())
        return Result.error("HTTP 403 Forbidden")

    mod = _make_module("always_blocked", validate_always_blocked)
    results = orchestrator.run_user_module(mod, "alice", ScanConfig())
    assert results[0].status == Status.ERROR
    assert None not in attempts
    assert attempts == ["http://p1:8080", "http://p2:8080"]
    assert mgr.stats().direct_fallbacks == 0


def test_retry_falls_back_to_direct_when_enabled():
    mgr = set_proxy_manager(
        proxies=["http://p1:8080"],
        fallback_direct=True,
        max_retries=2,
    )
    assert mgr is not None
    attempts: list[str | None] = []

    def validate_direct_ok(username: str) -> Result:
        p = get_proxy()
        attempts.append(p)
        if p is not None:
            return Result.error("Connection timed out")
        return Result.taken(url=f"https://example.com/{username}")

    mod = _make_module("direct_ok", validate_direct_ok)
    results = orchestrator.run_user_module(mod, "alice", ScanConfig())
    assert results[0].status == Status.TAKEN
    assert attempts == ["http://p1:8080", None]
    assert mgr.stats().direct_fallbacks == 1
    assert mgr.stats().recovered == 1


def test_non_retryable_errors_do_not_retry():
    mgr = set_proxy_manager(proxies=["http://p1:8080", "http://p2:8080"], max_retries=2)
    assert mgr is not None
    calls = 0

    def validate_parse_bug(username: str) -> Result:
        nonlocal calls
        calls += 1
        return Result.error("Unexpected JSON schema mismatch")

    mod = _make_module("parse_bug", validate_parse_bug)
    results = orchestrator.run_user_module(mod, "alice", ScanConfig())
    assert results[0].status == Status.ERROR
    assert calls == 1
    assert mgr.stats().retries == 0


def test_classify_retryable_error():
    assert classify_retryable_error("HTTP 429 Too Many Requests") == (True, True)
    assert classify_retryable_error("[403] Cloudflare block") == (True, True)
    assert classify_retryable_error("Connection timed out") == (True, False)
    assert classify_retryable_error("site has no validate_ function") == (False, False)
    assert classify_retryable_error("KeyError: 'profile'") == (False, False)


# ---------------------------------------------------------------------------
# Detailed Validation
# ---------------------------------------------------------------------------

@patch("httpx.AsyncClient")
def test_validate_proxies_detailed_classifies_statuses(mock_client):
    def side_effect(*args, **kwargs):
        proxy = kwargs.get("proxy")
        inst = MagicMock()
        if "ok" in proxy:
            resp = MagicMock(status_code=204)
            inst.get = AsyncMock(return_value=resp)
        elif "auth" in proxy:
            resp = MagicMock(status_code=407)
            inst.get = AsyncMock(return_value=resp)
        elif "slow" in proxy:
            inst.get = AsyncMock(side_effect=httpx.ConnectTimeout("timed out"))
        else:
            inst.get = AsyncMock(side_effect=RuntimeError("TLS certificate verify failed"))
        cm = MagicMock()
        cm.__aenter__.return_value = inst
        cm.__aexit__.return_value = None
        return cm

    mock_client.side_effect = side_effect
    results = validate_proxies_detailed(
        [
            "http://ok:8080",
            "http://auth:8080",
            "http://slow:8080",
            "http://tls:8080",
        ]
    )
    by_proxy = {r.proxy: r for r in results}
    assert by_proxy["http://ok:8080"].ok is True
    assert by_proxy["http://ok:8080"].latency_ms is not None
    assert by_proxy["http://auth:8080"].error_kind == "auth"
    assert by_proxy["http://slow:8080"].error_kind == "timeout"
    assert by_proxy["http://tls:8080"].error_kind == "tls"


# ---------------------------------------------------------------------------
# Saved Pool & CLI Subcommand UX
# ---------------------------------------------------------------------------

def test_saved_proxies_roundtrip_and_permissions(tmp_path, monkeypatch):
    pool_file = tmp_path / "proxies.txt"
    monkeypatch.setenv("DOXX_PROXIES_FILE", str(pool_file))

    added, total = add_saved_proxies(["1.2.3.4:8080:alice:secret", "socks5h://127.0.0.1:9050"])
    assert (added, total) == (2, 2)
    assert pool_file.exists()
    mode = os.stat(pool_file).st_mode & 0o777
    assert mode == 0o600

    # Deduplicates on second add
    added2, total2 = add_saved_proxies(["http://alice:secret@1.2.3.4:8080", "5.6.7.8:3128"])
    assert (added2, total2) == (1, 3)

    loaded = load_saved_proxies()
    assert len(loaded) == 3

    assert clear_saved_proxies() == 3
    assert load_saved_proxies() == []


def test_proxy_subcommand_add_list_remove_test_prune_clear(tmp_path, monkeypatch):
    pool_file = tmp_path / "proxies.txt"
    monkeypatch.setenv("DOXX_PROXIES_FILE", str(pool_file))

    import_file = tmp_path / "import.txt"
    import_file.write_text("10.0.0.1:8080:u:p\n10.0.0.2:8080\n")

    assert run_proxy_subcommand(["add", str(import_file), "socks5h://127.0.0.1:9050"]) == 0
    assert len(load_saved_proxies()) == 3
    assert run_proxy_subcommand(["list"]) == 0

    fake_checks = [
        ProxyCheckResult("http://u:p@10.0.0.1:8080", ok=True, latency_ms=250.0),
        ProxyCheckResult("http://10.0.0.2:8080", ok=False, error_kind="timeout", detail="timed out"),
        ProxyCheckResult("socks5h://127.0.0.1:9050", ok=True, latency_ms=90.0),
    ]
    with patch("doxxx.cli.proxy_cli.validate_with_progress", return_value=fake_checks):
        assert run_proxy_subcommand(["test", "--prune"]) == 0

    # Pruned dead proxy and sorted fastest-first
    assert load_saved_proxies() == ["socks5h://127.0.0.1:9050", "http://u:p@10.0.0.1:8080"]

    assert run_proxy_subcommand(["remove", "1"]) == 0
    assert load_saved_proxies() == ["http://u:p@10.0.0.1:8080"]

    assert run_proxy_subcommand(["clear"]) == 0
    assert load_saved_proxies() == []


def test_configure_scan_proxies_tor_and_cli_flags(tmp_path, monkeypatch):
    pool_file = tmp_path / "proxies.txt"
    monkeypatch.setenv("DOXX_PROXIES_FILE", str(pool_file))
    save_proxies(["http://saved:8080"])

    args = SimpleNamespace(
        tor=True,
        proxy=["http://inline:8080"],
        proxy_file=None,
        use_proxies=True,
        validate_proxies=False,
        proxy_strategy="round-robin",
        proxy_fallback=True,
        proxy_retries=3,
        timeout=5.0,
    )
    assert configure_scan_proxies(args) is True
    mgr = get_proxy_manager()
    assert mgr is not None
    assert mgr.proxies == [TOR_DEFAULT_PROXY, "http://inline:8080", "http://saved:8080"]
    assert mgr.strategy == "round-robin"
    assert mgr.fallback_direct is True
    assert mgr.max_retries == 3

    # Verify summary renderer handles live stats cleanly
    print_proxy_summary(mgr.stats())


def test_limits_check_proxy_retries():
    assert limits.check_proxy_retries(0) == 0
    assert limits.check_proxy_retries("3") == 3
    assert limits.check_proxy_retries(5) == 5
    with pytest.raises(ValueError):
        limits.check_proxy_retries(-1)
    with pytest.raises(ValueError):
        limits.check_proxy_retries(6)
    with pytest.raises(ValueError):
        limits.check_proxy_retries(True)


# ---------------------------------------------------------------------------
# Public Proxy Feed Fetcher & Phone Scan Integration
# ---------------------------------------------------------------------------

@patch("httpx.AsyncClient")
def test_fetch_public_proxies_merges_feeds_and_handles_errors(mock_client):
    async def fake_get(url: str):
        if "http-feed" in url:
            return MagicMock(status_code=200, text="1.1.1.1:8080\n2.2.2.2:8080\n1.1.1.1:8080\n")
        if "socks5-feed" in url:
            return MagicMock(status_code=200, text="3.3.3.3:1080\nsocks5h://4.4.4.4:1080\n")
        raise httpx.ConnectTimeout("feed down")

    inst = MagicMock()
    inst.get = AsyncMock(side_effect=fake_get)
    mock_client.return_value.__aenter__.return_value = inst
    mock_client.return_value.__aexit__.return_value = None

    test_feeds = (
        ("http", "f-http", "https://example.test/http-feed"),
        ("socks5", "f-socks5", "https://example.test/socks5-feed"),
        ("http", "f-dead", "https://example.test/dead-feed"),
    )
    report = fetch_public_proxies(protocol="all", sample=10, feeds=test_feeds)
    assert report.feeds_total == 3
    assert report.feeds_ok == 2
    assert "f-dead" in report.feed_errors
    assert report.total_fetched == 4
    assert set(report.candidates) == {
        "http://1.1.1.1:8080",
        "http://2.2.2.2:8080",
        "socks5://3.3.3.3:1080",
        "socks5h://4.4.4.4:1080",
    }

    with pytest.raises(ValueError, match="Invalid protocol"):
        fetch_public_proxies(protocol="ftp", feeds=test_feeds)


def test_proxy_subcommand_fetch_merges_replaces_and_limits(tmp_path, monkeypatch):
    pool_file = tmp_path / "proxies.txt"
    monkeypatch.setenv("DOXX_PROXIES_FILE", str(pool_file))
    save_proxies(["http://existing:8080"])

    fake_report = ProxyFetchReport(
        candidates=["http://a:8080", "http://b:8080", "socks5://c:1080"],
        total_fetched=300,
        feeds_ok=2,
        feeds_total=2,
    )
    fake_checks = [
        ProxyCheckResult("http://a:8080", ok=True, latency_ms=400.0),
        ProxyCheckResult("http://b:8080", ok=False, error_kind="timeout", detail="timed out"),
        ProxyCheckResult("socks5://c:1080", ok=True, latency_ms=110.0),
    ]

    with (
        patch("doxxx.cli.proxy_cli.fetch_public_proxies", return_value=fake_report),
        patch("doxxx.cli.proxy_cli.validate_with_progress", return_value=fake_checks),
    ):
        # Limit 1 + merge keeps fastest fetched proxy + existing saved proxy
        assert run_proxy_subcommand(["fetch", "--limit", "1"]) == 0
        assert load_saved_proxies() == ["socks5://c:1080", "http://existing:8080"]

        # --no-save does not modify saved pool
        assert run_proxy_subcommand(["fetch", "--limit", "2", "--replace", "--no-save"]) == 0
        assert load_saved_proxies() == ["socks5://c:1080", "http://existing:8080"]

        # --replace overwrites with fastest working proxies up to --limit
        assert run_proxy_subcommand(["fetch", "--limit", "2", "--replace"]) == 0
        assert load_saved_proxies() == ["socks5://c:1080", "http://a:8080"]


def test_phone_orchestrator_rotates_proxy_on_bot_challenge():
    mgr = set_proxy_manager(
        proxies=["http://p1:8080", "http://p2:8080"],
        max_retries=2,
    )
    assert mgr is not None
    attempts: list[str | None] = []

    async def validate_phonecheck(phone: str) -> Result:
        p = get_proxy()
        attempts.append(p)
        if p == "http://p1:8080":
            return Result.error("Blocked (HTTP 403 forbidden)")
        return Result.available()

    mod = ModuleType("doxxx.phone_scan.people_search.phonecheck")
    setattr(mod, "validate_phonecheck", validate_phonecheck)

    results = phone_orchestrator.run_phone_module_batch(mod, "+15551234567", ScanConfig())
    assert len(results) == 1
    assert results[0].status == Status.AVAILABLE
    assert attempts == ["http://p1:8080", "http://p2:8080"]
    assert mgr.stats().retries == 1
    assert mgr.stats().recovered == 1


def test_people_search_bot_challenge_does_not_rotate_or_burn_proxies():
    # Site-wide anti-bot challenges are not per-IP blocks: rotating would just
    # trip the cross-site quarantine breaker on healthy proxies.
    from doxxx.core.proxy import classify_retryable_error

    assert classify_retryable_error("Anti-bot challenge, check manually") == (False, False)

    mgr = set_proxy_manager(
        proxies=["http://p1:8080", "http://p2:8080"],
        max_retries=2,
    )
    assert mgr is not None
    attempts: list[str | None] = []

    async def validate_phonecheck(phone: str) -> Result:
        attempts.append(get_proxy())
        return Result.error("Anti-bot challenge, check manually")

    mod = ModuleType("doxxx.phone_scan.people_search.phonecheck")
    setattr(mod, "validate_phonecheck", validate_phonecheck)

    results = phone_orchestrator.run_phone_module_batch(mod, "+15551234567", ScanConfig())
    assert results[0].status == Status.ERROR
    assert len(attempts) == 1
    assert mgr.stats().retries == 0
    assert mgr.stats().quarantined == 0


def test_direct_fallback_counted_when_all_proxies_pre_quarantined():
    mgr = set_proxy_manager(
        proxies=["http://p1:8080"],
        failure_threshold=1,
        fallback_direct=True,
        max_retries=1,
    )
    assert mgr is not None
    mgr.record_failure("http://p1:8080", is_block=False)
    assert mgr.stats().quarantined == 1

    def validate_direct_immediate(username: str) -> Result:
        assert get_proxy() is None
        return Result.taken(url=f"https://example.com/{username}")

    mod = _make_module("direct_immediate", validate_direct_immediate)
    results = orchestrator.run_user_module(mod, "alice", ScanConfig())
    assert results[0].status == Status.TAKEN
    assert mgr.stats().direct_fallbacks == 1
