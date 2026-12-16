from doxxx.core import helpers as hl
from doxxx.utils import update as upd
import subprocess
import sys

def test_default_config():
    configs = hl.load_config()
    assert "auto_update_status" in configs
    # Make sure config.json has "auto_update_status" set to true
    assert configs["auto_update_status"]


def test_config_json(tmp_path, monkeypatch):
    cfg = tmp_path / "config.json"
    monkeypatch.setenv("DOXX_CONFIG", str(cfg))
    configs = hl.load_config()
    assert "auto_update_status" in configs
    # Should be default True
    assert configs["auto_update_status"] is True


def test_config_set(tmp_path, monkeypatch):
    cfg = tmp_path / "config.json"
    monkeypatch.setenv("DOXX_CONFIG", str(cfg))

    def get_status():
        return hl.load_config()["auto_update_status"]

    hl.save_config_value("auto_update_status", False)
    assert get_status() is False

    hl.save_config_value("auto_update_status", True)
    assert get_status() is True

def test_update_self_prints_message_on_install_failure(monkeypatch, capsys):
    calls = []

    def fake_check_call(cmd, *a, **kw):
        calls.append(cmd)
        if "uninstall" in cmd:
            return 0
        raise subprocess.CalledProcessError(1, cmd)

    monkeypatch.setattr(subprocess, "check_call", fake_check_call)

    upd.update_self()

    out = capsys.readouterr().out
    assert "Failed to update doxxx" in out
    assert len(calls) == 1
    assert calls[0][-1] == upd.GIT_URL


def test_update_self_reports_failure(monkeypatch):
    def fail(cmd, *a, **kw):
        raise subprocess.CalledProcessError(1, cmd)

    monkeypatch.setattr(subprocess, "check_call", fail)
    monkeypatch.setattr(upd, "_installer_command", lambda: [sys.executable, "-m", "pip", "install", "--upgrade", upd.GIT_URL])

    assert upd.update_self() is False


def test_update_self_reports_success(monkeypatch):
    monkeypatch.setattr(subprocess, "check_call", lambda cmd, *a, **kw: 0)
    monkeypatch.setattr(upd, "_installer_command", lambda: [sys.executable, "-m", "pip", "install", "--upgrade", upd.GIT_URL])

    assert upd.update_self() is True


def test_uv_tool_installs_update_through_uv(tmp_path, monkeypatch):
    """uv tool environments ship without pip, so ``python -m pip`` cannot work there."""
    (tmp_path / "uv-receipt.toml").write_text("[tool]\n")
    monkeypatch.setattr(upd.sys, "prefix", str(tmp_path))
    monkeypatch.setattr(upd.shutil, "which", lambda name: "/usr/local/bin/uv" if name == "uv" else None)

    assert upd._installer_command() == ["/usr/local/bin/uv", "tool", "install", "--force", upd.GIT_URL]


def test_no_installer_is_a_clean_failure(monkeypatch, capsys):
    monkeypatch.setattr(upd, "_installer_command", lambda: None)

    assert upd.update_self() is False
    assert "pip" in capsys.readouterr().out


def test_uv_tool_update_keeps_installed_extras(tmp_path, monkeypatch):
    (tmp_path / "uv-receipt.toml").write_text(
        '[tool]\nrequirements = [{ name = "doxxx", extras = ["full", "mcp"] }]\n'
    )
    monkeypatch.setattr(upd.sys, "prefix", str(tmp_path))
    monkeypatch.setattr(upd.shutil, "which", lambda name: "/usr/local/bin/uv" if name == "uv" else None)

    assert upd._installer_command() == [
        "/usr/local/bin/uv", "tool", "install", "--force", f"doxxx[full,mcp] @ {upd.GIT_URL}"
    ]
