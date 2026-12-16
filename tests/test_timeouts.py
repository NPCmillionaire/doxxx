"""-t must win over timeouts that individual modules hard-code (AGENTS.md rule 7)."""

import asyncio

import httpx
import pytest

from doxxx.core import email_orchestrator  # noqa: F401  (installs the httpx defaults)
from doxxx.core import impersonate
from doxxx.core.helpers import set_global_timeout


@pytest.fixture
def global_timeout():
    set_global_timeout(42.0)
    yield 42.0
    set_global_timeout(None)


def _recorder(seen):
    def handler(request):
        seen.append(request.extensions["timeout"]["read"])
        return httpx.Response(200)

    return httpx.MockTransport(handler)


def test_sync_client_per_request_timeout_yields_to_the_flag(global_timeout):
    seen = []
    with httpx.Client(transport=_recorder(seen)) as client:
        client.get("https://example.test/", timeout=6.0)
    assert seen == [global_timeout]


def test_async_client_per_request_timeout_yields_to_the_flag(global_timeout):
    seen = []

    async def go():
        async with httpx.AsyncClient(transport=_recorder(seen)) as client:
            await client.post("https://example.test/", timeout=3.0)

    asyncio.run(go())
    assert seen == [global_timeout]


def test_module_timeouts_stand_without_the_flag():
    seen = []
    with httpx.Client(transport=_recorder(seen)) as client:
        client.get("https://example.test/", timeout=6.0)
    assert seen == [6.0]


def test_impersonated_request_timeout_yields_to_the_flag(global_timeout, monkeypatch):
    calls = []

    class Session:
        def request(self, method, url, **kwargs):
            calls.append(kwargs["timeout"])

    monkeypatch.setattr(impersonate, "_get_warm_session", lambda *a: Session())
    impersonate.impersonate_request("https://example.test/", timeout=5)
    assert calls == [global_timeout]


def test_cached_impersonate_sessions_honour_the_flag(global_timeout, monkeypatch):
    """Modules that call get_warm_session().get(..., timeout=X) directly."""
    calls = []

    class Inner:
        def request(self, method, url, **kwargs):
            calls.append(kwargs.get("timeout"))

        def get(self, url, **kwargs):
            return self.request("GET", url, **kwargs)

    session = impersonate._enforce_global_timeout(Inner())
    session.get("https://example.test/", timeout=7)
    assert calls == [global_timeout]
