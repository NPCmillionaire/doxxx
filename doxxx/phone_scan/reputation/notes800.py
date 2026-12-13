"""800notes community caller-report lookup (US/CA NANP numbers).

Checks whether a phone number has community spam/caller complaint threads on
800notes.com. Passive — sends nothing to the number.
"""

import re

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.phone_exposure import CHALLENGE_MARKERS, parse_nanp_parts
from doxxx.core.result import Result

BASE = "https://800notes.com/Phone.aspx"
DEFAULT_TIMEOUT = 15.0
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
    )
}
_POST_RE = re.compile(r'class="oos_p"', re.IGNORECASE)


async def validate_notes800(phone: str) -> Result:
    """Check whether a US/CA number has user complaint posts on 800notes."""
    parts = parse_nanp_parts(phone)
    if not parts:
        return Result.error("US/CA numbers only")

    npa, nxx, line = parts
    formatted = f"{npa}-{nxx}-{line}"
    url = f"{BASE}/1-{formatted}"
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

    if response.status_code == 404 and "there are no" in body_lower:
        return Result.available(url=url)

    if response.status_code == 200 and formatted in body and "there are no" not in body_lower:
        posts = len(_POST_RE.findall(body))
        extra: dict[str, str | int] = {"formatted": formatted}
        if posts:
            extra["reports_on_page"] = posts
        return Result.taken(url=url, extra=extra)

    return Result.error(f"Unexpected HTTP {response.status_code}", url=url)
