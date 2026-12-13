"""Tildes community user profile check."""

import html
import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_USER_RE = re.compile(r"^[A-Za-z0-9_-]{3,20}$")
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)


def validate_tildes(user: str) -> Result:
    """Check whether a username exists on Tildes."""
    show_url = f"https://tildes.net/user/{user}"
    if not _USER_RE.fullmatch(user):
        return Result.available(url=show_url)

    url = f"https://tildes.net/user/{quote(user, safe='')}"

    def process(response) -> Result:
        body = response.text or ""
        title_match = _TITLE_RE.search(body)
        title = html.unescape(title_match.group(1)).strip() if title_match else ""

        if response.status_code in (404, 422) and ("404" in title or "not found" in title.lower()):
            return Result.available()

        if response.status_code == 200 and f"user: {user.lower()}" in title.lower() and "tildes" in title.lower():
            return Result.taken()

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(url, process, show_url=show_url, follow_redirects=True)
