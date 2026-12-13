"""MetaCPAN (Perl/CPAN) author lookup by public email.

Queries the official public MetaCPAN author search API. Passive — sends nothing.
"""

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.result import Result

SHOW_URL = "https://metacpan.org"
API_URL = "https://fastapi.metacpan.org/v1/author/_search"
DEFAULT_TIMEOUT = 15.0
HEADERS = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}


def _emails_match(source: dict, target_lower: str) -> bool:
    raw = source.get("email")
    if isinstance(raw, str):
        return raw.strip().lower() == target_lower
    if isinstance(raw, list):
        return any(isinstance(e, str) and e.strip().lower() == target_lower for e in raw)
    return False


async def validate_metacpan(email: str) -> Result:
    """Check whether an email address belongs to a public MetaCPAN author profile."""
    email_lower = email.strip().lower()
    timeout = get_global_timeout() or DEFAULT_TIMEOUT
    payload = {"query": {"term": {"email": email_lower}}, "size": 5}

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.post(API_URL, json=payload, headers=HEADERS)
    except httpx.TimeoutException:
        return Result.error("Connection timed out", url=SHOW_URL)
    except httpx.HTTPError as e:
        return Result.error(e, url=SHOW_URL)

    if response.status_code == 429:
        return Result.error("Rate limited", url=SHOW_URL)
    if response.status_code != 200:
        return Result.error(f"Unexpected HTTP {response.status_code}", url=SHOW_URL)

    try:
        data = response.json()
    except ValueError:
        return Result.error("Unexpected non-JSON response", url=SHOW_URL)

    hits_obj = data.get("hits") if isinstance(data, dict) else None
    if not isinstance(hits_obj, dict) or not isinstance(hits_obj.get("hits"), list):
        return Result.error("Unexpected response format", url=SHOW_URL)

    matched = None
    for hit in hits_obj["hits"]:
        src = hit.get("_source") if isinstance(hit, dict) else None
        if isinstance(src, dict) and _emails_match(src, email_lower):
            matched = src
            break

    if matched is None:
        return Result.available(url=SHOW_URL)

    pauseid = str(matched.get("pauseid") or "").strip()
    profile_url = f"{SHOW_URL}/author/{pauseid}" if pauseid else SHOW_URL
    extra: dict[str, str | int] = {}
    media: dict[str, str] = {}

    if pauseid:
        extra["pauseid"] = pauseid
    if matched.get("name"):
        extra["display_name"] = str(matched["name"]).strip()
    if matched.get("city"):
        extra["city"] = str(matched["city"]).strip()
    if matched.get("country"):
        extra["country"] = str(matched["country"]).strip()
    websites = matched.get("website")
    if isinstance(websites, list) and websites:
        clean_sites = [str(w).strip() for w in websites if w]
        if clean_sites:
            extra["website"] = ", ".join(clean_sites[:3])
    if matched.get("gravatar_url"):
        media["avatar"] = str(matched["gravatar_url"]).strip()

    return Result.taken(url=profile_url, extra=extra, media=media)
