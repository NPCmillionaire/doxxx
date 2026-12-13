"""Libravatar native avatar lookup by email hash.

Checks SHA-256 and MD5 hashes against seccdn.libravatar.org with redirects
disabled so Gravatar fallback redirects (/gravatarproxy/...) are not counted
as native Libravatar accounts. Passive — sends nothing.
"""

import hashlib

import httpx

from doxxx.core.helpers import get_global_timeout
from doxxx.core.result import Result

SHOW_URL = "https://www.libravatar.org"
CDN_BASE = "https://seccdn.libravatar.org/avatar"
DEFAULT_TIMEOUT = 15.0
HEADERS = {"User-Agent": "doxxx/1.5"}


async def validate_libravatar(email: str) -> Result:
    """Check whether an email address has a native avatar hosted on Libravatar."""
    email_clean = email.strip().lower()
    timeout = get_global_timeout() or DEFAULT_TIMEOUT
    hashes = (
        ("sha256", hashlib.sha256(email_clean.encode("utf-8")).hexdigest()),
        ("md5", hashlib.md5(email_clean.encode("utf-8")).hexdigest()),
    )

    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
            for hash_kind, digest in hashes:
                avatar_url = f"{CDN_BASE}/{digest}"
                response = await client.get(
                    avatar_url, params={"d": "404"}, headers=HEADERS
                )
                if response.status_code == 429:
                    return Result.error("Rate limited", url=SHOW_URL)
                content_type = response.headers.get("content-type", "").lower()
                if response.status_code == 200 and content_type.startswith("image/"):
                    return Result.taken(
                        url=avatar_url,
                        extra={"hash_type": hash_kind},
                        media={"avatar": avatar_url},
                    )
                location = response.headers.get("location", "").lower()
                is_gravatar_fallback = (
                    response.status_code in (301, 302) and "/gravatarproxy/" in location
                )
                if response.status_code != 404 and not is_gravatar_fallback:
                    return Result.error(f"Unexpected HTTP {response.status_code}", url=SHOW_URL)
            return Result.available(url=SHOW_URL)
    except httpx.TimeoutException:
        return Result.error("Connection timed out", url=SHOW_URL)
    except httpx.HTTPError as e:
        return Result.error(e, url=SHOW_URL)
