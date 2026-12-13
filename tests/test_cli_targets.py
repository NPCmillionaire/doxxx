from argparse import Namespace

import pytest

from doxxx.__main__ import resolve_target


def _args(**kw):
    base = dict(target=None, username=None, email=None, phone=None)
    base.update(kw)
    return Namespace(**base)


def test_positional_email():
    assert resolve_target(_args(target="a@b.com")) == ("email", "a@b.com")


def test_positional_at_handle():
    assert resolve_target(_args(target="@johndoe")) == ("username", "johndoe")


def test_positional_phone_is_normalized():
    assert resolve_target(_args(target="(212) 555-0143")) == ("phone", "+12125550143")


def test_phone_flag_normalized():
    assert resolve_target(_args(phone="212.555.0143")) == ("phone", "+12125550143")


def test_phone_flag_invalid_raises():
    with pytest.raises(ValueError, match="Invalid phone number"):
        resolve_target(_args(phone="+1 000"))


def test_positional_plus_flag_conflict():
    with pytest.raises(ValueError, match="either a positional target or a target flag"):
        resolve_target(_args(target="johndoe", username="other"))


def test_username_flag_overrides_detection():
    assert resolve_target(_args(username="1234567890")) == ("username", "1234567890")


def test_no_target():
    assert resolve_target(_args()) == (None, None)


def test_positional_plus_file_flag_conflict():
    with pytest.raises(ValueError, match="either a positional target or a target flag"):
        resolve_target(_args(target="+1 000", username_file="names.txt"))


def test_list_phone_flag(monkeypatch, capsys):
    import sys

    import doxxx.__main__ as cli

    monkeypatch.setattr(sys, "argv", ["doxxx", "-lp"])
    cli.main()
    out = capsys.readouterr().out
    assert "Phone Modules" in out
    assert "Numberinfo" in out


def test_phone_unknown_module_error_says_phone(monkeypatch, capsys):
    import sys

    import doxxx.__main__ as cli

    monkeypatch.setattr(sys, "argv", ["doxxx", "-ph", "+12125550143", "-m", "nope", "--no-banner"])
    monkeypatch.setattr(cli, "check_for_updates", lambda: None)
    with pytest.raises(SystemExit) as exc_info:
        cli.main()
    assert exc_info.value.code == 1
    assert "Phone module 'nope' not found" in capsys.readouterr().out


def test_region_flag_parses_international_national_formats():
    assert resolve_target(_args(phone="020 7946 0958", region="GB")) == (
        "phone",
        "+442079460958",
    )
    assert resolve_target(_args(target="020 7946 0958", region="gb")) == (
        "phone",
        "+442079460958",
    )
    with pytest.raises(ValueError, match="Invalid phone region"):
        resolve_target(_args(phone="020 7946 0958", region="ZZ"))


def test_phone_exposure_summary_renders_opt_out_links(capsys):
    from doxxx.cli.tips import print_phone_exposure_summary
    from doxxx.core.result import Result

    res = Result.error(
        "Blocked by bot challenge, check manually",
        site_name="Whitepages",
        url="https://www.whitepages.com/phone/1-212-555-0143",
        extra={
            "check_manually": "https://www.whitepages.com/phone/1-212-555-0143",
            "opt_out": "https://www.whitepages.com/suppression-requests",
        },
        is_phone=True,
    )
    print_phone_exposure_summary([res])
    out = capsys.readouterr().out
    assert "Whitepages" in out
    assert "suppression-requests" in out
