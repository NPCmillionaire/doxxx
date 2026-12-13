"""Tellows community caller-reputation lookup via the public basic JSON API.

Reports only community spam/reputation metadata (score, comment count, search
volume, caller categories, region). Passive — sends nothing to the number.
"""

import json
from urllib.parse import quote

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.phone import normalize_phone
from doxxx.core.result import Result

API_BASE = "https://www.tellows.com/basic/num"
WEB_BASE = "https://www.tellows.com/num"
DEFAULT_TIMEOUT = 15.0
HEADERS = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}


def _decode_leading_json(text: str) -> dict | None:
    """Parse the leading JSON object (Tellows appends trailing status text)."""
    stripped = text.lstrip()
    if not stripped.startswith("{"):
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(stripped)
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


async def validate_tellows(phone: str) -> Result:
    """Check whether a phone number has community reputation comments on Tellows."""
    normalized = normalize_phone(phone)
    if not normalized:
        return Result.error(f"Invalid phone number: {phone}")

    digits = normalized.lstrip("+")
    show_url = f"{WEB_BASE}/{digits}"
    url = f"{API_BASE}/{quote(normalized, safe='+')}"
    timeout = get_global_timeout() or DEFAULT_TIMEOUT

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(url, params={"json": "1"}, headers=HEADERS)
    except httpx.TimeoutException:
        return Result.error("Connection timed out", url=show_url)
    except httpx.HTTPError as e:
        return Result.error(e, url=show_url)

    if response.status_code == 429:
        return Result.error("Rate limited", url=show_url)
    if response.status_code != 200:
        return Result.error(f"Unexpected HTTP {response.status_code}", url=show_url)

    data = _decode_leading_json(response.text or "")
    info = data.get("tellows") if isinstance(data, dict) else None
    if not isinstance(info, dict) or "comments" not in info:
        return Result.error("Unexpected Tellows response format", url=show_url)

    try:
        comments = int(str(info.get("comments", "0")).strip())
    except ValueError:
        return Result.error("Unparseable Tellows comment count", url=show_url)

    if comments <= 0:
        return Result.available(url=show_url)

    extra: dict[str, str | int] = {"comments": comments}
    if info.get("score"):
        extra["tellows_score"] = f"{info['score']}/9"
    if info.get("searches") and str(info["searches"]).isdigit():
        extra["searches"] = int(info["searches"])
    if info.get("location"):
        extra["location"] = str(info["location"]).strip()
    if info.get("country"):
        extra["country"] = str(info["country"]).strip()

    caller_types = info.get("callerTypes")
    if isinstance(caller_types, dict) and isinstance(caller_types.get("caller"), list):
        labels = [
            f"{c['name']} ({c['count']})"
            for c in caller_types["caller"]
            if isinstance(c, dict) and c.get("name") and c.get("count")
        ]
        if labels:
            extra["caller_types"] = ", ".join(labels[:5])

    return Result.taken(url=show_url, extra=extra)
