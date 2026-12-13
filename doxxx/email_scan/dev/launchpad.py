"""Launchpad (Canonical / Ubuntu) public profile lookup by email.

Uses Launchpad's public read-only REST API (`people?ws.op=getByEmail`).
Sends nothing to the email address.
"""

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.result import Result

SHOW_URL = "https://launchpad.net"
API_URL = "https://api.launchpad.net/1.0/people"
DEFAULT_TIMEOUT = 15.0
HEADERS = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}


async def validate_launchpad(email: str) -> Result:
    """Check whether an email address is linked to a public Launchpad account."""
    email_clean = email.strip()
    timeout = get_global_timeout() or DEFAULT_TIMEOUT

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(
                API_URL,
                params={"ws.op": "getByEmail", "email": email_clean},
                headers=HEADERS,
            )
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

    if data is None:
        return Result.available(url=SHOW_URL)
    if not isinstance(data, dict) or not data.get("name"):
        return Result.error("Unexpected response format", url=SHOW_URL)

    profile_url = str(data.get("web_link") or f"{SHOW_URL}/~{data['name']}")
    extra: dict[str, str | int | bool] = {"username": str(data["name"])}
    if data.get("display_name"):
        extra["display_name"] = str(data["display_name"]).strip()
    if data.get("description"):
        extra["bio"] = str(data["description"]).strip()
    if isinstance(data.get("karma"), int):
        extra["karma"] = data["karma"]
    if data.get("date_created"):
        extra["created"] = str(data["date_created"])[:10]
    if data.get("time_zone"):
        extra["timezone"] = str(data["time_zone"])

    return Result.taken(url=profile_url, extra=extra)
