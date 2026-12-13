"""Shared helpers for privacy-preserving people-search phone exposure checks.

People-search modules report only whether a public directory listing exists,
the listing URL, and the site's official opt-out/removal link — never listing
contents (names, addresses, relatives, ages). Bot challenges return an error
with manual-check and opt-out links rather than attempting a bypass.
"""

from __future__ import annotations

from typing import Callable, Sequence

import phonenumbers

from doxxx.core.impersonate import impersonate_request_async
from doxxx.core.phone import DEFAULT_REGION
from doxxx.core.result import Result

SUPPORTED_NANP_REGIONS = frozenset({"US", "CA"})

CHALLENGE_MARKERS: tuple[str, ...] = (
    "managed challenge",
    "just a moment",
    "cf-chl",
    "cf-turnstile",
    # Not "challenge-platform": Cloudflare injects /cdn-cgi/challenge-platform/
    # bot-management JS into ordinary pages, so it appears on real results too.
    "attention required",
    "checking if the site connection is secure",
    "verify you are human",
    "perimeterx",
    "px-captcha",
    "datadome",
    "access denied",
    "enable javascript and cookies to continue",
    "pardon our interruption",
    "bot protection",
    "captcha",
)


def parse_nanp_parts(
    phone: str,
    supported_regions: frozenset[str] = SUPPORTED_NANP_REGIONS,
) -> tuple[str, str, str] | None:
    """Parse a US/CA (or configured NANP) number into ``(npa, nxx, line)``."""
    try:
        parsed = phonenumbers.parse(phone, DEFAULT_REGION)
    except phonenumbers.NumberParseException:
        return None
    if (
        phonenumbers.is_possible_number_with_reason(parsed)
        != phonenumbers.ValidationResult.IS_POSSIBLE
    ):
        return None
    if parsed.country_code != 1:
        return None
    region = phonenumbers.region_code_for_number(parsed)
    if region is not None and region not in supported_regions:
        return None
    digits = str(parsed.national_number)
    if len(digits) != 10:
        return None
    return digits[:3], digits[3:6], digits[6:]


async def check_people_search_exposure(
    phone: str,
    *,
    url_builder: Callable[[str, str, str], str],
    opt_out_url: str,
    not_found_markers: Sequence[str],
    found_markers: Sequence[str] = (),
    supported_regions: frozenset[str] = SUPPORTED_NANP_REGIONS,
    unsupported_msg: str = "US/CA numbers only",
    allow_redirects: bool = False,
) -> Result:
    """Run a non-PII exposure check against a people-search directory.

    Never extracts listing contents and never bypasses anti-bot challenges.
    """
    parts = parse_nanp_parts(phone, supported_regions=supported_regions)
    if not parts:
        return Result.error(unsupported_msg)

    url = url_builder(*parts)
    manual = {"opt_out": opt_out_url, "check_manually": url}

    try:
        r = await impersonate_request_async(url, allow_redirects=allow_redirects)
    except Exception as e:
        return Result.error(e, url=url, extra=manual)

    body_lower = (r.text or "").lower()
    if r.status_code in (403, 429, 503) or any(m in body_lower for m in CHALLENGE_MARKERS):
        return Result.error("Anti-bot challenge, check manually", url=url, extra=manual)

    if r.status_code in (200, 404) and any(m.lower() in body_lower for m in not_found_markers):
        return Result.available(url=url, extra={"opt_out": opt_out_url})

    if (
        r.status_code == 200
        and found_markers
        and any(m.lower() in body_lower for m in found_markers)
    ):
        return Result.taken(url=url, extra={"opt_out": opt_out_url})

    return Result.error(
        f"Unrecognized response (HTTP {r.status_code}), check manually",
        url=url,
        extra=manual,
    )
