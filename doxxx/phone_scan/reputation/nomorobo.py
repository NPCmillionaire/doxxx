"""Nomorobo robocall directory lookup (US/CA NANP numbers).

Checks whether a phone number is flagged in Nomorobo's public robocall lookup.
Passive — sends nothing to the number.
"""

import html
import re

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.phone_exposure import CHALLENGE_MARKERS, parse_nanp_parts
from doxxx.core.result import Result

BASE = "https://www.nomorobo.com/lookup"
DEFAULT_TIMEOUT = 15.0
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
    )
}
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)
_DESC_RE = re.compile(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)', re.IGNORECASE)


async def validate_nomorobo(phone: str) -> Result:
    """Check whether a US/CA phone number is flagged as a robocaller on Nomorobo."""
    parts = parse_nanp_parts(phone)
    if not parts:
        return Result.error("US/CA numbers only")

    digits = "1" + "".join(parts)
    url = f"{BASE}/{digits}"
    timeout = get_global_timeout() or DEFAULT_TIMEOUT

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(url, headers=HEADERS)
    except httpx.TimeoutException:
        return Result.error("Connection timed out", url=url)
    except httpx.HTTPError as e:
        return Result.error(e, url=url)

    body = response.text or ""
    body_lower = body.lower()
    if response.status_code in (403, 429, 503) or any(m in body_lower for m in CHALLENGE_MARKERS):
        return Result.error("Blocked by bot challenge or rate limit", url=url)
    if response.status_code != 200:
        return Result.error(f"Unexpected HTTP {response.status_code}", url=url)

    title_match = _TITLE_RE.search(body)
    title = html.unescape(title_match.group(1)).strip() if title_match else ""
    title_lower = title.lower()

    if "unknown caller" in title_lower and "nomorobo" in title_lower:
        return Result.available(url=url)

    if "nomorobo" in title_lower and any(
        marker in title_lower
        for marker in ("robocaller", "political", "charity", "telemarketer", "scam")
    ):
        extra: dict[str, str] = {"classification": title.split(" - ")[1].strip() if " - " in title else "Flagged"}
        desc = _DESC_RE.search(body)
        if desc:
            extra["summary"] = html.unescape(desc.group(1)).strip()
        return Result.taken(url=url, extra=extra)

    return Result.error("Unrecognized Nomorobo response", url=url)
