from types import SimpleNamespace

from doxxx.core import impersonate
from doxxx.core.result import Result, Status


class FakeSession:
    instances = []

    def __init__(self, impersonate=None, proxies=None):
        self.impersonate = impersonate
        self.proxies = proxies
        self.calls = []
        FakeSession.instances.append(self)

    def get(self, url, **kwargs):
        return self.request("GET", url, **kwargs)

    def request(self, method, url, **kwargs):
        self.calls.append((url, kwargs))
        return SimpleNamespace(status_code=200, headers={}, text="ok")


def _reset(monkeypatch):
    impersonate._sessions.clear()
    impersonate._warmed.clear()
    FakeSession.instances.clear()
    if impersonate.cffi is None:
        monkeypatch.setattr(impersonate, "cffi", SimpleNamespace(Session=FakeSession))
    else:
        monkeypatch.setattr(impersonate.cffi, "Session", FakeSession)
    monkeypatch.setattr(impersonate, "get_proxy", lambda: None)


def _process(response):
    return Result.taken() if response.status_code == 200 else Result.error("bad")


def test_warmup_runs_once_and_session_is_reused(monkeypatch):
    _reset(monkeypatch)

    r1 = impersonate.impersonate_validate(
        "https://site/a", _process, warmup_url="https://site/", show_url="SHOWN"
    )
    r2 = impersonate.impersonate_validate(
        "https://site/b", _process, warmup_url="https://site/"
    )

    assert r1.status == Status.TAKEN
    assert r1.url == "SHOWN"
    assert r2.status == Status.TAKEN

    assert len(FakeSession.instances) == 1
    session = FakeSession.instances[0]
    urls = [call[0] for call in session.calls]
    assert urls == ["https://site/", "https://site/a", "https://site/b"]

    profile_kwargs = session.calls[1][1]
    assert profile_kwargs.get("allow_redirects") is False
    assert profile_kwargs.get("timeout") == impersonate.DEFAULT_TIMEOUT


def test_request_reuses_warm_session(monkeypatch):
    _reset(monkeypatch)

    impersonate.impersonate_validate(
        "https://site/a", _process, warmup_url="https://site/"
    )
    resp = impersonate.impersonate_request(
        "https://site/graphql", method="POST", warmup_url="https://site/", json=[{"q": 1}]
    )

    assert resp.status_code == 200
    assert len(FakeSession.instances) == 1
    session = FakeSession.instances[0]
    urls = [call[0] for call in session.calls]
    # warm-up happens once, then the GET and the follow-up POST reuse it
    assert urls == ["https://site/", "https://site/a", "https://site/graphql"]


def test_each_origin_gets_its_own_warmup(monkeypatch):
    _reset(monkeypatch)

    impersonate.impersonate_validate(
        "https://one.test/profile", _process, warmup_url="https://one.test/"
    )
    impersonate.impersonate_validate(
        "https://two.test/profile", _process, warmup_url="https://two.test/"
    )

    urls = [call[0] for call in FakeSession.instances[0].calls]
    assert urls == [
        "https://one.test/",
        "https://one.test/profile",
        "https://two.test/",
        "https://two.test/profile",
    ]


def test_exception_becomes_error_result(monkeypatch):
    _reset(monkeypatch)

    def boom(response):
        raise RuntimeError("kaboom")

    res = impersonate.impersonate_validate(
        "https://site/a", boom, warmup_url="https://site/", show_url="SHOWN"
    )

    assert res.status == Status.ERROR
    assert res.url == "SHOWN"


def test_get_warm_session_and_timeout(monkeypatch):
    _reset(monkeypatch)

    session = impersonate.get_warm_session(warmup_url="https://site/")
    assert session is not None
    assert len(FakeSession.instances) == 1
    assert FakeSession.instances[0].calls[0][0] == "https://site/"

    timeout = impersonate.get_impersonate_timeout()
    assert timeout == impersonate.DEFAULT_TIMEOUT


def test_httpx_fallback_when_curl_cffi_missing(monkeypatch):
    impersonate._sessions.clear()
    impersonate._warmed.clear()
    monkeypatch.setattr(impersonate, "cffi", None)
    monkeypatch.setattr(impersonate, "get_proxy", lambda: None)

    recorded = []

    class FakeHttpxClient:
        def __init__(self, **kwargs):
            self.init_kwargs = kwargs

        def request(self, method, url, **kwargs):
            recorded.append((method, url, kwargs))
            return SimpleNamespace(status_code=200, headers={}, text="ok")

        def get(self, url, **kwargs):
            return self.request("GET", url, **kwargs)

        def post(self, url, **kwargs):
            return self.request("POST", url, **kwargs)

        def close(self):
            pass

    monkeypatch.setattr(impersonate.httpx, "Client", FakeHttpxClient)

    res = impersonate.impersonate_validate(
        "https://site/profile", _process, warmup_url="https://site/"
    )
    assert res.status == Status.TAKEN
    assert recorded[0][0] == "GET" and recorded[0][1] == "https://site/"
    assert recorded[1][0] == "GET" and recorded[1][1] == "https://site/profile"
    # allow_redirects must be translated to httpx's follow_redirects
    assert recorded[1][2].get("follow_redirects") is False
    assert "allow_redirects" not in recorded[1][2]


# --- review fixes: dependency, fallback warning, httpx adapter parity ---

def test_curl_cffi_is_a_core_dependency():
    """It was moved to an extra once, which silently turned impersonation off
    for every plain `pip install doxxx`."""
    import re
    from pathlib import Path

    block = re.search(r"^dependencies = \[(.*?)^\]", Path("pyproject.toml").read_text(), re.S | re.M)
    assert block and '"curl_cffi' in block.group(1)


def test_missing_curl_cffi_is_announced_once(monkeypatch, capsys):
    from doxxx.core import impersonate as imp

    monkeypatch.setattr(imp, "cffi", None)
    monkeypatch.setattr(imp, "_warned_no_impersonation", False)
    imp.create_impersonate_session()
    imp.create_impersonate_session()

    err = capsys.readouterr().err
    assert err.count("curl_cffi is not installed") == 1


def _adapter_with(handler):
    import httpx
    from doxxx.core import impersonate as imp

    adapter = imp._HttpxSessionAdapter()
    adapter._client = httpx.Client(transport=httpx.MockTransport(handler))
    return adapter


def test_fallback_adapter_follows_redirects_and_reports_url_as_text():
    import httpx

    def handler(request):
        if request.url.path == "/start":
            return httpx.Response(302, headers={"location": "https://example.test/end"})
        return httpx.Response(200, text="done")

    response = _adapter_with(handler).get("https://example.test/start")
    assert response.status_code == 200
    assert isinstance(response.url, str) and response.url.endswith("/end")


def test_fallback_adapter_get_honours_the_global_timeout(monkeypatch):
    import httpx
    from doxxx.core import impersonate as imp
    from doxxx.core.helpers import set_global_timeout

    seen = []

    def handler(request):
        seen.append(request.extensions["timeout"]["read"])
        return httpx.Response(200)

    session = imp._enforce_global_timeout(_adapter_with(handler))
    set_global_timeout(9.0)
    try:
        session.get("https://example.test/", timeout=2)
    finally:
        set_global_timeout(None)
    assert seen == [9.0]
