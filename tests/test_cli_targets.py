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
