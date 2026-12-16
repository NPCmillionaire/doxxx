from doxxx.utils import updater_logic


def test_skips_prompt_when_remote_unreachable(monkeypatch, capsys):
    monkeypatch.setattr(
        updater_logic, "load_config", lambda: {"auto_update_status": True}
    )
    monkeypatch.setattr(updater_logic, "get_remote_version", lambda url: None)
    monkeypatch.setattr(
        updater_logic, "load_local_version", lambda: ("1.4.1.9", "local")
    )

    called = []
    monkeypatch.setattr("builtins.input", lambda *_: called.append(True))

    updater_logic.check_for_updates()

    out = capsys.readouterr().out
    assert "New version available" not in out
    assert "Could not reach GitHub" in out
    assert called == []  # input() never invoked


def test_prompts_when_real_update_available(monkeypatch, capsys):
    monkeypatch.setattr(
        updater_logic, "load_config", lambda: {"auto_update_status": True}
    )
    monkeypatch.setattr(updater_logic, "get_remote_version", lambda url: "9.9.9")
    monkeypatch.setattr(
        updater_logic, "load_local_version", lambda: ("1.4.1.9", "local")
    )
    monkeypatch.setattr("builtins.input", lambda _: "n")

    updater_logic.check_for_updates()

    out = capsys.readouterr().out
    assert "New version available" in out


def test_no_prompt_when_up_to_date(monkeypatch, capsys):
    monkeypatch.setattr(
        updater_logic, "load_config", lambda: {"auto_update_status": True}
    )
    monkeypatch.setattr(updater_logic, "get_remote_version", lambda url: "1.4.1.9")
    monkeypatch.setattr(
        updater_logic, "load_local_version", lambda: ("1.4.1.9", "local")
    )

    called = []
    monkeypatch.setattr("builtins.input", lambda *_: called.append(True))

    updater_logic.check_for_updates()

    out = capsys.readouterr().out
    assert "New version available" not in out
    assert called == []

def test_failed_update_is_reported_and_the_run_continues(monkeypatch, capsys):
    monkeypatch.setattr(
        updater_logic, "load_config", lambda: {"auto_update_status": True}
    )
    monkeypatch.setattr(updater_logic, "get_remote_version", lambda url: "9.9.9")
    monkeypatch.setattr(
        updater_logic, "load_local_version", lambda: ("1.4.1.9", "local")
    )
    monkeypatch.setattr(updater_logic.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _: "y")
    monkeypatch.setattr(updater_logic, "update_self", lambda: False)

    updater_logic.check_for_updates()  # must not sys.exit

    assert "Update successful" not in capsys.readouterr().out


def test_no_update_prompt_without_a_terminal(monkeypatch, capsys):
    monkeypatch.setattr(
        updater_logic, "load_config", lambda: {"auto_update_status": True}
    )
    monkeypatch.setattr(updater_logic, "get_remote_version", lambda url: "9.9.9")
    monkeypatch.setattr(
        updater_logic, "load_local_version", lambda: ("1.4.1.9", "local")
    )
    monkeypatch.setattr(updater_logic.sys.stdin, "isatty", lambda: False)

    called = []
    monkeypatch.setattr("builtins.input", lambda *_: called.append(True))

    updater_logic.check_for_updates()

    assert called == []
    assert "New version available" in capsys.readouterr().out


def _remote(monkeypatch, version):
    calls = []
    monkeypatch.setattr(
        updater_logic, "get_remote_version", lambda url: calls.append(url) or version
    )
    return calls


def test_no_prompt_when_the_local_build_is_newer(monkeypatch, capsys):
    """A dev build ahead of the published version must not be offered a downgrade."""
    monkeypatch.setattr(updater_logic, "load_config", lambda: {"auto_update_status": True})
    _remote(monkeypatch, "1.7.0.0")
    monkeypatch.setattr(updater_logic, "load_local_version", lambda: ("1.7.0.1", "git"))
    monkeypatch.setattr("builtins.input", lambda *_: (_ for _ in ()).throw(AssertionError("prompted")))

    updater_logic.check_for_updates()

    assert "New version available" not in capsys.readouterr().out


def test_versions_compare_numerically():
    assert updater_logic.is_newer("1.10.0.0", "1.9.9.9")
    assert updater_logic.is_newer("1.7.0.1", "1.7.0")
    assert not updater_logic.is_newer("1.7.0.0", "1.7.0")
    assert not updater_logic.is_newer("garbage", "1.0.0")


def test_github_is_asked_at_most_once_a_day(monkeypatch):
    monkeypatch.setattr(updater_logic, "load_config", lambda: {"auto_update_status": True})
    calls = _remote(monkeypatch, "1.4.1.9")
    monkeypatch.setattr(updater_logic, "load_local_version", lambda: ("1.4.1.9", "local"))

    updater_logic.check_for_updates()
    updater_logic.check_for_updates()

    assert len(calls) == 1


def test_a_stale_check_is_refreshed(monkeypatch):
    import json
    import time

    monkeypatch.setattr(updater_logic, "load_config", lambda: {"auto_update_status": True})
    calls = _remote(monkeypatch, "1.4.1.9")
    monkeypatch.setattr(updater_logic, "load_local_version", lambda: ("1.4.1.9", "local"))
    cache = updater_logic._cache_path()
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"checked_at": time.time() - 2 * 86400, "latest": "1.0"}))

    updater_logic.check_for_updates()

    assert len(calls) == 1
