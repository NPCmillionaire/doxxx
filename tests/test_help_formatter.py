from doxxx.cli.proxy_cli import _build_proxy_subparser


def test_proxy_help_uses_own_usage_and_examples(capsys, monkeypatch):
    monkeypatch.setenv("COLUMNS", "120")
    _build_proxy_subparser().print_help()
    out = capsys.readouterr().out
    assert "doxxx proxy" in out
    assert "TARGET | -u USER" not in out  # main CLI usage must not leak in
    assert "COMMANDS" in out and "fetch" in out
    assert "doxxx proxy fetch --limit 25" in out


def test_proxy_subcommand_help_has_no_banner_or_examples(capsys, monkeypatch):
    monkeypatch.setenv("COLUMNS", "120")
    parser = _build_proxy_subparser()
    fetch = parser._subparsers._group_actions[0].choices["fetch"]
    fetch.print_help()
    out = capsys.readouterr().out
    assert "doxxx proxy fetch" in out
    assert "EXAMPLES" not in out
    assert "--limit" in out


def test_proxy_bad_limit_is_clean_usage_error(capsys):
    import pytest

    with pytest.raises(SystemExit):
        _build_proxy_subparser().parse_args(["fetch", "--limit", "9999"])
    err = capsys.readouterr().err
    assert "<lambda>" not in err
    assert "at most 500" in err
