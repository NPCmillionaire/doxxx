"""Should I Answer community phone-reputation lookup (US/CA NANP numbers).

Reports community rating and review count only. Passive — sends nothing.
"""

import json
import re

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.phone_exposure import CHALLENGE_MARKERS, parse_nanp_parts
from doxxx.core.result import Result

BASE = "https://www.shouldianswer.com/phone-number"
DEFAULT_TIMEOUT = 15.0
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
    )
}
_LD_JSON_RE = re.compile(r'<script[^>]+ld\+json[^>]*>(.*?)</script>', re.DOTALL | re.IGNORECASE)


def _extract_aggregate_rating(body: str) -> tuple[str, int] | None:
    for block in _LD_JSON_RE.findall(body):
        try:
            obj = json.loads(block)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        agg = obj.get("aggregateRating")
        if not isinstance(agg, dict):
            continue
        rating_val = str(agg.get("ratingValue") or "").strip()
        raw_count = str(agg.get("reviewCount") or agg.get("ratingCount") or "0").strip()
        if rating_val and raw_count.isdigit() and int(raw_count) > 0:
            return rating_val, int(raw_count)
    return None


def _rating_label(rating_val: str) -> str:
    try:
        score = float(rating_val)
    except ValueError:
        return ""
    if score <= 2.0:
        return "negative"
    if score < 4.0:
        return "neutral"
    return "positive"


async def validate_shouldianswer(phone: str) -> Result:
    """Check whether a US/CA number has community caller ratings on Should I Answer."""
    parts = parse_nanp_parts(phone)
    if not parts:
        return Result.error("US/CA numbers only")

    digits = "".join(parts)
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

    rating = _extract_aggregate_rating(body)
    if rating is not None:
        rating_val, reviews = rating
        extra: dict[str, str | int] = {"rating": f"{rating_val}/5", "reviews": reviews}
        label = _rating_label(rating_val)
        if label:
            extra["assessment"] = label
        return Result.taken(url=url, extra=extra)

    if "no reviews for this number yet" in body_lower:
        return Result.available(url=url)

    return Result.error("Unrecognized Should I Answer page layout", url=url)
