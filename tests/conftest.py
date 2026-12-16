import pytest


@pytest.fixture(autouse=True)
def _isolated_user_config(tmp_path_factory, monkeypatch):
    """Point every test at a throwaway config, so no test reads or writes the
    developer's real ~/.config/doxxx (preferences, API keys, update cache)."""
    cfg_dir = tmp_path_factory.mktemp("doxxx-config")
    monkeypatch.setenv("DOXX_CONFIG", str(cfg_dir / "config.json"))
