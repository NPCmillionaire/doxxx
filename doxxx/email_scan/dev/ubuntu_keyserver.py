"""Ubuntu OpenPGP keyserver (keyserver.ubuntu.com) email lookup via HKP.

Passive public key lookup — sends nothing to the email address.
"""

from datetime import datetime, timezone
from urllib.parse import quote, unquote

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.result import Result

SHOW_URL = "https://keyserver.ubuntu.com"
LOOKUP_URL = f"{SHOW_URL}/pks/lookup"
DEFAULT_TIMEOUT = 15.0
HEADERS = {"User-Agent": "doxxx/1.5"}


def _parse_hkp_index(body: str) -> dict[str, str | int]:
    extra: dict[str, str | int] = {}
    fingerprints: list[str] = []
    uids: list[str] = []
    first_bits = ""
    first_created = ""

    for raw_line in body.splitlines():
        line = raw_line.strip()
        if line.startswith("pub:"):
            parts = line.split(":")
            if len(parts) > 1 and parts[1]:
                fingerprints.append(parts[1])
                if len(fingerprints) == 1:
                    if len(parts) > 3 and parts[3]:
                        first_bits = parts[3]
                    if len(parts) > 4 and parts[4].isdigit():
                        dt = datetime.fromtimestamp(int(parts[4]), tz=timezone.utc)
                        first_created = dt.strftime("%Y-%m-%d")
        elif line.startswith("uid:"):
            parts = line.split(":")
            if len(parts) > 1 and parts[1]:
                uid = unquote(parts[1]).strip()
                if uid and uid not in uids:
                    uids.append(uid)

    if fingerprints:
        extra["fingerprint"] = fingerprints[0]
        extra["key_count"] = len(fingerprints)
    if first_bits:
        extra["key_bits"] = first_bits
    if first_created:
        extra["created"] = first_created
    if uids:
        extra["uids"] = ", ".join(uids[:5])
    return extra


async def validate_ubuntu_keyserver(email: str) -> Result:
    """Check whether an email address appears in public PGP keys on keyserver.ubuntu.com."""
    email_clean = email.strip()
    timeout = get_global_timeout() or DEFAULT_TIMEOUT
    search_url = f"{LOOKUP_URL}?search={quote(email_clean, safe='')}&fingerprint=on&op=index"

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
            response = await client.get(
                LOOKUP_URL,
                params={"op": "index", "options": "mr", "exact": "on", "search": email_clean},
                headers=HEADERS,
            )
    except httpx.TimeoutException:
        return Result.error("Connection timed out", url=SHOW_URL)
    except httpx.HTTPError as e:
        return Result.error(e, url=SHOW_URL)

    if response.status_code == 429:
        return Result.error("Rate limited", url=SHOW_URL)
    if response.status_code == 404 and "not found" in response.text.lower():
        return Result.available(url=SHOW_URL)
    if response.status_code == 200 and "\npub:" in f"\n{response.text}":
        extra = _parse_hkp_index(response.text)
        return Result.taken(url=search_url, extra=extra)
    return Result.error(f"Unexpected HTTP {response.status_code}", url=SHOW_URL)
