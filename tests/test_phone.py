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


PEOPLE_SEARCH_DIR = __import__("pathlib").Path(__file__).resolve().parents[1] / "doxxx" / "phone_scan" / "people_search"
PEOPLE_SEARCH_MODULES = sorted(
    p.stem for p in PEOPLE_SEARCH_DIR.glob("*.py") if p.name != "__init__.py"
)


@pytest.mark.anyio
@pytest.mark.parametrize("name", PEOPLE_SEARCH_MODULES)
async def test_people_search_modules_can_report_listed(name):
    import importlib

    mod = importlib.import_module(f"doxxx.phone_scan.people_search.{name}")
    assert mod.FOUND_MARKERS, f"{name} has no FOUND_MARKERS; it can never return Listed"
    assert not set(m.lower() for m in mod.FOUND_MARKERS) & set(
        m.lower() for m in mod.NOT_FOUND_MARKERS
    )
    validate = getattr(mod, f"validate_{name}")
    body = f"<html><h2>{mod.FOUND_MARKERS[0].title()}</h2></html>"
    with patch(
        "doxxx.core.phone_exposure.impersonate_request_async",
        new=AsyncMock(return_value=SimpleNamespace(status_code=200, text=body)),
    ):
        res = await validate("+12125550143")
    assert res.status == Status.TAKEN
    assert res.extra == {"opt_out": mod.OPT_OUT_URL}


def test_site_name_override_round_trips_to_module():
    from doxxx.core.helpers import find_phone_module, get_site_name

    for query in ("enum_dns", "ENUM DNS", "Enum.dns"):
        found = find_phone_module(query)
        assert len(found) == 1, query
        assert get_site_name(found[0]) == "ENUM DNS"


@pytest.mark.anyio
async def test_cloudflare_passive_bot_script_is_not_a_challenge():
    # Cloudflare injects /cdn-cgi/challenge-platform/ JS into ordinary pages;
    # a real not-found page carrying it must still read as Not Listed.
    body = (
        "<script>var u='/cdn-cgi/challenge-platform/scripts/jsd/main.js?ray=1'</script>"
        "<h1>No results found</h1>"
    )
    with patch(
        "doxxx.core.phone_exposure.impersonate_request_async",
        new=AsyncMock(return_value=SimpleNamespace(status_code=404, text=body)),
    ):
        res = await check_people_search_exposure(
            "+12125550143",
            url_builder=lambda a, b, c: f"https://example.test/{a}{b}{c}",
            opt_out_url="https://example.test/optout",
            not_found_markers=("no results found",),
            found_markers=("possible relatives",),
        )
    assert res.status == Status.AVAILABLE
