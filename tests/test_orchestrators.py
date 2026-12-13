"""Behavioral tests for the user, email and phone scan orchestrators.

Uses in-memory fake modules and patched category loaders, so no network or
real scan modules are involved.
"""

import asyncio
import time
import types
from pathlib import Path

import httpx
import pytest

from doxxx.core import email_orchestrator, orchestrator, phone_orchestrator
from doxxx.core.helpers import ScanConfig, set_global_timeout
from doxxx.core.result import Result, Status


def _mod(name: str, func=None, *, attr: str | None = None, **attrs) -> types.ModuleType:
    mod = types.ModuleType(f"fake.{name}")
    mod.__file__ = f"/fake/{name}.py"
    if func is not None:
        setattr(mod, attr or f"validate_{name}", func)
    for k, v in attrs.items():
        setattr(mod, k, v)
    return mod


@pytest.fixture(autouse=True)
def _reset_timeout():
    set_global_timeout(None)
    yield
    set_global_timeout(None)


@pytest.fixture
def fake_categories(monkeypatch, tmp_path):
    """Patch category discovery for all three orchestrators.

    Returns a dict the test fills with ``{category: [modules]}``.
    """
    registry: dict[str, list[types.ModuleType]] = {}

    def load_categories(*_a, **_k):
        return {name: tmp_path / name for name in registry}

    def load_modules(path: Path):
        return list(registry.get(path.name, []))

    for target in (orchestrator, email_orchestrator, phone_orchestrator):
        monkeypatch.setattr(target, "load_modules", load_modules, raising=False)
    monkeypatch.setattr(orchestrator, "load_categories", load_categories)
    monkeypatch.setattr(email_orchestrator, "load_categories", load_categories)
    monkeypatch.setattr(phone_orchestrator, "load_phone_categories", load_categories)
    return registry


# --------------------------------------------------------------------------
# user orchestrator: worker behaviour
# --------------------------------------------------------------------------


def _run_user_worker(module, configs=None):
    async def go():
        return await orchestrator._async_worker(
            module, "alice", asyncio.Semaphore(1), configs or ScanConfig(), cat_override="Dev"
        )

    return asyncio.run(go())


def test_user_worker_reports_missing_validator():
    res = _run_user_worker(_mod("novalidator"))
    assert res.status == Status.ERROR
    assert "no validate_ function" in str(res.reason)
    assert res.category == "Dev"


def test_user_worker_skips_loud_modules_unless_allowed(monkeypatch):
    monkeypatch.setattr(orchestrator, "is_loud", lambda name: True)
    mod = _mod("loudsite", lambda u: Result.taken())
    assert _run_user_worker(mod).status == Status.SKIPPED
    assert _run_user_worker(mod, ScanConfig(allow_loud=True)).status == Status.TAKEN


def test_user_worker_runs_sync_and_async_validators():
    async def async_validate(user):
        return Result.taken(extra={"seen": user})

    sync_res = _run_user_worker(_mod("syncsite", lambda u: Result.available()))
    async_res = _run_user_worker(_mod("asyncsite", async_validate))
    assert sync_res.status == Status.AVAILABLE
    assert sync_res.username == "alice"
    assert async_res.status == Status.TAKEN
    assert async_res.extra["seen"] == "alice"


def test_user_worker_converts_exceptions_to_errors():
    def boom(user):
        raise RuntimeError("kaboom")

    res = _run_user_worker(_mod("boom", boom))
    assert res.status == Status.ERROR
    assert "kaboom" in str(res.reason)


def test_user_worker_times_out_slow_modules(monkeypatch):
    set_global_timeout(0.01)
    monkeypatch.setattr(
        orchestrator.asyncio,
        "wait_for",
        _shrinking_wait_for(asyncio.wait_for, 0.05),
    )

    async def slow(user):
        await asyncio.sleep(1)
        return Result.taken()

    res = _run_user_worker(_mod("slow", slow))
    assert res.status == Status.ERROR
    assert "timed out" in str(res.reason)


def _shrinking_wait_for(real_wait_for, timeout):
    async def wait_for(aw, timeout_arg=None, **kw):  # noqa: ARG001
        return await real_wait_for(aw, timeout=timeout)

    return wait_for


# --------------------------------------------------------------------------
# user orchestrator: batch runners
# --------------------------------------------------------------------------


def test_run_user_full_groups_by_category_and_hides_misses(fake_categories, capsys):
    fake_categories["dev"] = [_mod("gitsite", lambda u: Result.taken())]
    fake_categories["social"] = [
        _mod("chirp", lambda u: Result.available()),
        _mod("pics", lambda u: Result.taken()),
    ]

    results = orchestrator.run_user_full("alice", ScanConfig())
    by_site = {r.site_name: r for r in results}
    assert {r.category for r in results} == {"Dev", "Social"}
    assert by_site["Pics"].status == Status.TAKEN
    assert by_site["Chirp"].status == Status.AVAILABLE

    out = capsys.readouterr().out
    assert "Gitsite" in out and "Pics" in out
    assert "Chirp" not in out  # misses hidden without --all


def test_run_user_full_show_all_prints_every_result(fake_categories, capsys):
    fake_categories["social"] = [_mod("chirp", lambda u: Result.available())]
    orchestrator.run_user_full("alice", ScanConfig(show_all=True))
    out = capsys.readouterr().out
    assert "SOCIAL" in out.upper() and "Chirp" in out


def test_run_user_category_batch_uses_folder_name(fake_categories, tmp_path):
    fake_categories["gaming"] = [_mod("arcade", lambda u: Result.taken())]
    results = orchestrator.run_user_category(tmp_path / "gaming", "alice", ScanConfig(show_all=True))
    assert [r.category for r in results] == ["Gaming"]


def test_run_user_module_single(capsys):
    results = orchestrator.run_user_module(_mod("solo", lambda u: Result.taken()), "alice", ScanConfig())
    assert len(results) == 1 and results[0].status == Status.TAKEN


def test_run_batch_empty_is_noop():
    assert asyncio.run(orchestrator._run_batch([], "alice", ScanConfig())) == []


# --------------------------------------------------------------------------
# request helpers
# --------------------------------------------------------------------------


class _FakeClient:
    def __init__(self, response=None, exc=None):
        self.calls = []
        self.response = response
        self.exc = exc

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if self.exc:
            raise self.exc
        return self.response


def _response(status=200, text=""):
    return httpx.Response(status, text=text, request=httpx.Request("GET", "https://x.test"))


def test_make_request_defaults_and_overrides(monkeypatch):
    client = _FakeClient(_response())
    seen = {}

    def get_client(http2, proxy, verify):
        seen.update(http2=http2, proxy=proxy, verify=verify)
        return client

    monkeypatch.setattr(orchestrator, "get_client", get_client)
    monkeypatch.setattr(orchestrator, "get_proxy", lambda: "http://p:1")

    orchestrator.make_request("https://x.test/a", show_url="ignored")
    method, url, kwargs = client.calls[-1]
    assert method == "GET" and url == "https://x.test/a"
    assert kwargs["timeout"] == 5.0
    assert "User-Agent" in kwargs["headers"]
    assert "show_url" not in kwargs
    assert seen == {"http2": False, "proxy": "http://p:1", "verify": True}

    set_global_timeout(9.0)
    orchestrator.make_request(
        "https://x.test/b", method="post", http2=True, verify=False, proxy=None,
        headers={"X": "1"}, timeout=1.0,
    )
    method, _, kwargs = client.calls[-1]
    assert method == "POST"
    assert kwargs["timeout"] == 9.0  # global -t wins over module timeout
    assert kwargs["headers"] == {"X": "1"}
    assert seen == {"http2": True, "proxy": None, "verify": False}


def test_make_request_propagates_timeouts(monkeypatch):
    client = _FakeClient(exc=httpx.ReadTimeout("slow"))
    monkeypatch.setattr(orchestrator, "get_client", lambda *a: client)
    with pytest.raises(httpx.ReadTimeout):
        orchestrator.make_request("https://x.test")


def test_get_client_is_cached_per_key():
    a = orchestrator.get_client(False, None, True)
    assert orchestrator.get_client(False, None, True) is a
    assert orchestrator.get_client(False, None, False) is not a


def test_generic_validate_sets_display_url_and_catches_errors(monkeypatch):
    monkeypatch.setattr(orchestrator, "make_request", lambda url, **kw: _response(200, "hi"))
    res = orchestrator.generic_validate("https://x.test", lambda r: Result.taken(), show_url="https://show")
    assert res.status == Status.TAKEN and res.url == "https://show"

    def explode(url, **kw):
        raise httpx.ConnectError("down")

    monkeypatch.setattr(orchestrator, "make_request", explode)
    res = orchestrator.generic_validate("https://x.test", lambda r: Result.taken(), show_url="https://show")
    assert res.status == Status.ERROR and res.url == "https://show"


@pytest.mark.parametrize(
    ("status", "expected"),
    [(404, Status.AVAILABLE), (200, Status.TAKEN), (500, Status.ERROR)],
)
def test_status_validate(monkeypatch, status, expected):
    monkeypatch.setattr(orchestrator, "make_request", lambda url, **kw: _response(status))
    assert orchestrator.status_validate("https://x.test", [404, 410], 200).status == expected


def test_status_validate_rejects_overlapping_codes(monkeypatch):
    monkeypatch.setattr(orchestrator, "make_request", lambda url, **kw: _response(200))
    res = orchestrator.status_validate("https://x.test", 200, 200)
    assert res.status == Status.ERROR and "Invalid status match" in str(res.reason)


# --------------------------------------------------------------------------
# email orchestrator
# --------------------------------------------------------------------------


def test_email_worker_passes_allow_loud_and_handles_sync(monkeypatch):
    seen = {}

    async def loud_aware(email, allow_loud=False):
        seen["allow_loud"] = allow_loud
        return Result.taken()

    def sync_validate(email):
        return Result.available()

    async def go(mod, cfg):
        return await email_orchestrator._async_worker(mod, "a@b.test", asyncio.Semaphore(1), cfg)

    res = asyncio.run(go(_mod("aware", loud_aware), ScanConfig(allow_loud=True)))
    assert res.status == Status.TAKEN and seen["allow_loud"] is True
    assert res.is_email is True

    res = asyncio.run(go(_mod("plain", sync_validate), ScanConfig()))
    assert res.status == Status.AVAILABLE


def test_email_worker_skips_loud_and_reports_missing_validator(monkeypatch):
    monkeypatch.setattr(email_orchestrator, "is_loud", lambda name, kind=None: True)

    async def go(mod):
        return await email_orchestrator._async_worker(mod, "a@b.test", asyncio.Semaphore(1), ScanConfig())

    assert asyncio.run(go(_mod("loud", lambda e: Result.taken()))).status == Status.SKIPPED
    assert asyncio.run(go(_mod("empty"))).status == Status.ERROR


def test_email_worker_converts_exceptions():
    async def boom(email):
        raise ValueError("bad")

    async def go():
        return await email_orchestrator._async_worker(
            _mod("boom", boom), "a@b.test", asyncio.Semaphore(1), ScanConfig()
        )

    res = asyncio.run(go())
    assert res.status == Status.ERROR and "bad" in str(res.reason)


def test_run_email_full_and_category_batches(fake_categories, tmp_path, capsys):
    async def hit(email):
        return Result.taken()

    async def miss(email):
        return Result.available()

    fake_categories["dev"] = [_mod("forge", hit)]
    fake_categories["shopping"] = [_mod("mart", miss)]

    full = email_orchestrator.run_email_full_batch("a@b.test", ScanConfig(show_all=True))
    assert {(r.site_name, r.status) for r in full} == {("Forge", Status.TAKEN), ("Mart", Status.AVAILABLE)}
    out = capsys.readouterr().out
    assert "DEV" in out.upper() and "SHOPPING" in out.upper()

    cat = email_orchestrator.run_email_category_batch(tmp_path / "dev", "a@b.test", ScanConfig(show_all=True))
    assert [r.category for r in cat] == ["Dev"]


def test_email_httpx_patch_applies_proxy_and_global_timeout(monkeypatch):
    monkeypatch.setattr(email_orchestrator, "get_proxy", lambda: None)
    set_global_timeout(7.0)
    client = httpx.Client()
    try:
        assert client.timeout.read == 7.0
    finally:
        client.close()

    async def make_async():
        async with httpx.AsyncClient() as c:
            return c.timeout.read

    assert asyncio.run(make_async()) == 7.0


# --------------------------------------------------------------------------
# phone orchestrator
# --------------------------------------------------------------------------


def test_run_phone_category_and_full_batches(fake_categories, tmp_path, capsys):
    async def listed(phone):
        return Result.taken()

    async def clean(phone):
        return Result.available()

    fake_categories["people_search"] = [_mod("broker", listed)]
    fake_categories["info"] = [_mod("plan", clean)]

    full = phone_orchestrator.run_phone_full_batch("+12125550143", ScanConfig(show_all=True))
    assert {r.site_name for r in full} == {"Broker", "Plan"}
    assert all(r.is_phone for r in full)

    cat = phone_orchestrator.run_phone_category_batch(
        tmp_path / "people_search", "+12125550143", ScanConfig(show_all=True)
    )
    assert [r.category for r in cat] == ["People_search"]
    assert cat[0].status == Status.TAKEN
    assert "PEOPLE_SEARCH" in capsys.readouterr().out.upper()


def test_orchestrators_stream_results_as_they_finish(fake_categories):
    order = []

    def fast(user):
        order.append("fast")
        return Result.taken()

    def slow(user):
        time.sleep(0.05)
        order.append("slow")
        return Result.taken()

    fake_categories["dev"] = [_mod("slowsite", slow), _mod("fastsite", fast)]
    results = orchestrator.run_user_full("alice", ScanConfig(show_all=True))
    assert len(results) == 2
    assert order[0] == "fast"  # concurrent, not sequential
