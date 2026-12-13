"""SpamCalls.net international community spam-report lookup.

Checks SpamCalls.net with redirects disabled so redirects to neighboring phone
numbers never cause false positives. Passive — sends nothing to the number.
"""

import html
import re

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.phone import normalize_phone
from doxxx.core.result import Result

BASE = "https://spamcalls.net/en/num"
DEFAULT_TIMEOUT = 15.0
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
    )
}
_INTERSTITIAL_MARKERS = (
    "<title>just a moment",
    "attention required!",
    "verify you are human",
    "cf-turnstile",
)
_OG_TITLE_RE = re.compile(
    r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)', re.IGNORECASE
)
_REPORTS_RE = re.compile(r"\((\d+)\s+user\s+reports?\)", re.IGNORECASE)


async def validate_spamcalls(phone: str) -> Result:
    """Check whether an E.164 phone number has community spam reports on SpamCalls.net."""
    normalized = normalize_phone(phone)
    if not normalized:
        return Result.error(f"Invalid phone number: {phone}")

    digits = normalized.lstrip("+")
    url = f"{BASE}/{digits}"
    timeout = get_global_timeout() or DEFAULT_TIMEOUT

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
            response = await client.get(url, headers=HEADERS)
    except httpx.TimeoutException:
        return Result.error("Connection timed out", url=url)
    except httpx.HTTPError as e:
        return Result.error(e, url=url)

    body = response.text or ""
    body_lower = body.lower()
    if response.status_code in (403, 429, 503) or any(
        m in body_lower for m in _INTERSTITIAL_MARKERS
    ):
        return Result.error("Blocked by bot challenge or rate limit", url=url)

    # SpamCalls returns 410 Gone for unreported numbers and 301/302 to a nearby
    # reported number when the exact number has no page.
    if response.status_code == 410:
        return Result.available(url=url)
    if response.status_code in (301, 302):
        location = response.headers.get("location", "")
        if not location.rstrip("/").endswith(f"/{digits}"):
            return Result.available(url=url)

    if response.status_code != 200:
        return Result.error(f"Unexpected HTTP {response.status_code}", url=url)

    og_match = _OG_TITLE_RE.search(body)
    og_title = html.unescape(og_match.group(1)).strip() if og_match else ""
    if f"+{digits}" not in og_title:
        return Result.available(url=url)

    rep_match = _REPORTS_RE.search(og_title)
    if rep_match:
        count = int(rep_match.group(1))
        if count > 0:
            return Result.taken(url=url, extra={"user_reports": count, "title": og_title})
        return Result.available(url=url)

    return Result.error("Unrecognized SpamCalls page layout", url=url)
