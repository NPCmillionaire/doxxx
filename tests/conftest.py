import pytest


@pytest.fixture(autouse=True)
def _isolated_user_config(tmp_path_factory, monkeypatch):
    """Point every test at a throwaway config, so no test reads or writes the
    developer's real ~/.config/doxxx (preferences, API keys, update cache)."""
    cfg_dir = tmp_path_factory.mktemp("doxxx-config")
    monkeypatch.setenv("DOXX_CONFIG", str(cfg_dir / "config.json"))


@pytest.fixture(autouse=True)
def _reset_network_globals():
    """A proxy pool or -t value left behind by one test must not route the next
    test's requests (the patched httpx.Client picks the pool up implicitly)."""
    yield
    from doxxx.core.helpers import set_global_timeout
    from doxxx.core.proxy import set_proxy_manager

    set_proxy_manager(proxies=None)
    set_global_timeout(None)
