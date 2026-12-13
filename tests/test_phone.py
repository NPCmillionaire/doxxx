from doxxx.core.phone import detect_target_kind, normalize_phone, phone_info


def test_normalize_us_with_separators():
    assert normalize_phone("(212) 555-0143") == "+12125550143"
    assert normalize_phone("212.555.0143") == "+12125550143"


def test_normalize_international():
    assert normalize_phone("+44 20 7946 0958") == "+442079460958"


def test_normalize_rejects_non_numbers():
    assert normalize_phone("hello") is None
    assert normalize_phone("+1 000") is None


def test_detect_email():
    assert detect_target_kind("a@b.com") == ("email", "a@b.com")


def test_detect_at_handle_is_username():
    assert detect_target_kind("@johndoe") == ("username", "johndoe")


def test_detect_phone():
    assert detect_target_kind("+1 212 555 0143")[0] == "phone"
    assert detect_target_kind("212-555-0143")[0] == "phone"


def test_detect_plain_username():
    assert detect_target_kind("john_doe") == ("username", "john_doe")


def test_phone_info_country():
    info = phone_info("+12125550143")
    assert info["country"] == "US"
    assert info["international"] == "+1 212-555-0143"
