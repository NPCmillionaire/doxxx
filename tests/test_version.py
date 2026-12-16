import json
from types import SimpleNamespace
from doxxx.core import version


def test_load_local_version(tmp_path, monkeypatch):
    vf = tmp_path / "version.json"
    vf.write_text(json.dumps({"version": "9.9.9", "version_type": "local"}))
    monkeypatch.setattr(version, "VERSION_FILE", vf)
    ver, typ = version.load_local_version()
    assert ver == "9.9.9"
    assert typ == "local"


def test_get_remote_version(monkeypatch):
    monkeypatch.setattr(version.httpx, "get",
                        lambda url, **kwargs: SimpleNamespace(json=lambda: {"version": "2.0.0"}))
    assert version.get_remote_version("http://fake") == "2.0.0"


def test_remote_version_check_follows_the_scan_proxy(monkeypatch):
    """--tor / --proxy promise that every request is routed; the update check is one."""
    seen = {}

    def fake_get(url, **kwargs):
        seen.update(kwargs)
        return SimpleNamespace(json=lambda: {"version": "2.0.0"})

    monkeypatch.setattr(version.httpx, "get", fake_get)
    monkeypatch.setattr(version, "get_proxy", lambda: "socks5h://127.0.0.1:9050")

    assert version.get_remote_version("http://fake") == "2.0.0"
    assert seen["proxy"] == "socks5h://127.0.0.1:9050"
