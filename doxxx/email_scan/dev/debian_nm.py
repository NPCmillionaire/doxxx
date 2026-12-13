"""Debian New Member / Contributor database lookup by email.

Uses the public read-only API at nm.debian.org. Sends nothing to the email.
"""

from datetime import datetime, timezone

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.result import Result

SHOW_URL = "https://nm.debian.org"
API_URL = f"{SHOW_URL}/api/people"
DEFAULT_TIMEOUT = 15.0
HEADERS = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}


async def validate_debian_nm(email: str) -> Result:
    """Check whether an email address is registered in the Debian NM people directory."""
    email_clean = email.strip()
    timeout = get_global_timeout() or DEFAULT_TIMEOUT

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(API_URL, params={"email": email_clean}, headers=HEADERS)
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

    records = data.get("r") if isinstance(data, dict) else None
    if not isinstance(records, list):
        return Result.error("Unexpected response format", url=SHOW_URL)

    if not records:
        return Result.available(url=SHOW_URL)

    person = records[0]
    if not isinstance(person, dict):
        return Result.error("Unexpected record format", url=SHOW_URL)

    rel_url = str(person.get("url") or "")
    profile_url = f"{SHOW_URL}{rel_url}" if rel_url.startswith("/") else SHOW_URL
    extra: dict[str, str] = {}
    if person.get("uid"):
        extra["username"] = str(person["uid"]).strip()
    if person.get("fullname"):
        extra["fullname"] = str(person["fullname"]).strip()
    if person.get("status"):
        extra["debian_status"] = str(person["status"]).strip()
    if person.get("fpr"):
        extra["pgp_fingerprint"] = str(person["fpr"]).strip()
    created = str(person.get("created") or "")
    if created.isdigit():
        extra["created"] = datetime.fromtimestamp(int(created), tz=timezone.utc).strftime("%Y-%m-%d")

    return Result.taken(url=profile_url, extra=extra)
