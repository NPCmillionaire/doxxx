"""CyberBackgroundChecks exposure check.

Reports only where a reverse-phone listing would live and how to request
removal. It never extracts listing contents (names, addresses, relatives, ages).

The site sits behind a Cloudflare managed challenge for scripted clients, and
doxxx does not bypass bot challenges, so this module returns an error with the
listing and opt-out URLs for a manual check in a browser. A verdict is only
returned if the site ever serves a response carrying an explicit marker.
"""

import phonenumbers

from doxxx.core.impersonate import impersonate_request_async
from doxxx.core.result import Result

BASE = "https://www.cyberbackgroundchecks.com"
OPT_OUT_URL = f"{BASE}/removal"
CHALLENGE_MARKERS = ("Managed Challenge", "Just a moment", "cf-chl", "challenge-platform")
NOT_FOUND_MARKER = "No results found"


def _listing_url(phone: str) -> str | None:
    try:
        parsed = phonenumbers.parse(phone, None)
    except phonenumbers.NumberParseException:
        return None
    if parsed.country_code != 1:
        return None
    n = str(parsed.national_number)
    if len(n) != 10:
        return None
    return f"{BASE}/phone/{n[:3]}-{n[3:6]}-{n[6:]}"


async def validate_cyberbackgroundchecks(phone: str) -> Result:
    url = _listing_url(phone)
    if not url:
        return Result.error("US/CA numbers only")
    manual = {"opt_out": OPT_OUT_URL, "check_manually": url}

    try:
        r = await impersonate_request_async(url)
    except Exception as e:
        return Result.error(e, url=url, extra=manual)

    body = r.text or ""
    if r.status_code in (403, 429, 503) or any(m in body for m in CHALLENGE_MARKERS):
        return Result.error("Blocked by bot challenge, check manually", url=url, extra=manual)
    if r.status_code == 200 and NOT_FOUND_MARKER in body:
        return Result.available(url=url, extra={"opt_out": OPT_OUT_URL})
    return Result.error(
        f"Unrecognized response (HTTP {r.status_code}), check manually", url=url, extra=manual
    )
