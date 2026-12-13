"""Mailvelope public key server email lookup.

Passive public key lookup — sends nothing to the email address.
"""

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.result import Result

SHOW_URL = "https://keys.mailvelope.com"
API_URL = f"{SHOW_URL}/api/v1/key"
DEFAULT_TIMEOUT = 15.0
HEADERS = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}


async def validate_mailvelope(email: str) -> Result:
    """Check whether an email address has a verified public key on keys.mailvelope.com."""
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
    if response.status_code == 404 and "key not found" in response.text.lower():
        return Result.available(url=SHOW_URL)
    if response.status_code != 200:
        return Result.error(f"Unexpected HTTP {response.status_code}", url=SHOW_URL)

    try:
        data = response.json()
    except ValueError:
        return Result.error("Unexpected non-JSON response", url=SHOW_URL)

    if not isinstance(data, dict) or not (data.get("fingerprint") or data.get("keyId")):
        return Result.error("Unexpected response format", url=SHOW_URL)

    extra: dict[str, str | int | bool] = {}
    if data.get("keyId"):
        extra["key_id"] = str(data["keyId"])
    if data.get("fingerprint"):
        extra["fingerprint"] = str(data["fingerprint"])
    if data.get("algorithm"):
        extra["algorithm"] = str(data["algorithm"])
    if data.get("keySize"):
        extra["key_size"] = int(data["keySize"])
    if data.get("created"):
        extra["created"] = str(data["created"])[:10]

    user_ids = data.get("userIds")
    if isinstance(user_ids, list) and user_ids:
        first = user_ids[0]
        if isinstance(first, dict):
            if first.get("name"):
                extra["name"] = str(first["name"])
            if "verified" in first:
                extra["verified"] = bool(first["verified"])

    return Result.taken(url=SHOW_URL, extra=extra)
