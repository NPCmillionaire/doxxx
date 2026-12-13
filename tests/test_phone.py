from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from doxxx.core.phone import (
    detect_target_kind,
    normalize_phone,
    normalize_region,
    numbering_plan_info,
    phone_info,
)
from doxxx.core.phone_exposure import check_people_search_exposure, parse_nanp_parts
from doxxx.core.result import Status


def test_normalize_us_with_separators():
    assert normalize_phone("(212) 555-0143") == "+12125550143"
    assert normalize_phone("212.555.0143") == "+12125550143"


def test_normalize_international():
    assert normalize_phone("+44 20 7946 0958") == "+442079460958"


def test_normalize_rejects_non_numbers():
    assert normalize_phone("hello") is None
    assert normalize_phone("+1 000") is None
    assert normalize_phone("555-0143") is None
    assert normalize_phone("1234567") is None


def test_detect_email():
    assert detect_target_kind("a@b.com") == ("email", "a@b.com")


def test_detect_at_handle_is_username():
    assert detect_target_kind("@johndoe") == ("username", "johndoe")


def test_detect_phone():
    assert detect_target_kind("+1 212 555 0143")[0] == "phone"
    assert detect_target_kind("212-555-0143")[0] == "phone"
    assert detect_target_kind("+1 000")[0] == "phone"


def test_detect_plain_username():
    assert detect_target_kind("john_doe") == ("username", "john_doe")
    assert detect_target_kind("2026-12-12") == ("username", "2026-12-12")
    assert detect_target_kind("1234567") == ("username", "1234567")


def test_phone_info_country():
    info = phone_info("+12125550143")
    assert info["country"] == "US"
    assert info["international"] == "+1 212-555-0143"
    assert info["national"] == "(212) 555-0143"


def test_phone_info_accepts_national_and_cleans_timezones():
    info = phone_info("(212) 555-0143")
    assert info["country"] == "US"

    unassigned = phone_info("+15551234567")
    assert "timezones" not in unassigned
    assert unassigned["valid"] == "no"

    toll_free = phone_info("+18005550199")
    assert "more)" in toll_free["timezones"]


def test_normalize_region_and_international_national_formats():
    assert normalize_region("gb") == "GB"
    assert normalize_region(None) == "US"
    with pytest.raises(ValueError, match="Invalid phone region"):
        normalize_region("ZZ")
    assert normalize_phone("020 7946 0958", region="GB") == "+442079460958"
    assert detect_target_kind("020 7946 0958", region="GB") == ("phone", "020 7946 0958")


def test_numbering_plan_info_and_range_classification():
    us_drama = numbering_plan_info("+12125550143")
    assert us_drama["e164"] == "+12125550143"
    assert us_drama["rfc3966"] == "tel:+1-212-555-0143"
    assert us_drama["nanp_npa"] == "212"
    assert us_drama["nanp_nxx"] == "555"
    assert us_drama["nanp_line"] == "0143"
    assert "drama" in us_drama["range_classification"]

    toll = numbering_plan_info("+18005550199")
    assert "toll-free" in toll["range_classification"]

    uk_drama = numbering_plan_info("+442079460958")
    assert "Ofcom" in uk_drama["range_classification"]


def test_parse_nanp_parts_filters_non_us_ca():
    assert parse_nanp_parts("+12125550143") == ("212", "555", "0143")
    assert parse_nanp_parts("(212) 555-0143") == ("212", "555", "0143")
    assert parse_nanp_parts("+18765550143") is None  # Jamaica (+1 but not US/CA)
    assert parse_nanp_parts("+442079460958") is None


@pytest.mark.anyio
async def test_check_people_search_exposure_verdicts():
    def url_builder(a: str, b: str, c: str) -> str:
        return f"https://example.test/phone/{a}-{b}-{c}"

    opt_out = "https://example.test/removal"

    with patch(
        "doxxx.core.phone_exposure.impersonate_request_async",
        new=AsyncMock(return_value=SimpleNamespace(status_code=403, text="Just a moment")),
    ):
        blocked = await check_people_search_exposure(
            "+12125550143",
            url_builder=url_builder,
            opt_out_url=opt_out,
            not_found_markers=("no results found",),
        )
        assert blocked.status == Status.ERROR
        assert blocked.extra["opt_out"] == opt_out
        assert blocked.extra["check_manually"] == "https://example.test/phone/212-555-0143"

    with patch(
        "doxxx.core.phone_exposure.impersonate_request_async",
        new=AsyncMock(return_value=SimpleNamespace(status_code=200, text="No results found")),
    ):
        avail = await check_people_search_exposure(
            "+12125550143",
            url_builder=url_builder,
            opt_out_url=opt_out,
            not_found_markers=("no results found",),
        )
        assert avail.status == Status.AVAILABLE
        assert avail.extra == {"opt_out": opt_out}

    with patch(
        "doxxx.core.phone_exposure.impersonate_request_async",
        new=AsyncMock(return_value=SimpleNamespace(status_code=200, text="Listing found marker")),
    ):
        taken = await check_people_search_exposure(
            "+12125550143",
            url_builder=url_builder,
            opt_out_url=opt_out,
            not_found_markers=("no results found",),
            found_markers=("listing found marker",),
        )
        assert taken.status == Status.TAKEN
        assert taken.extra == {"opt_out": opt_out}
