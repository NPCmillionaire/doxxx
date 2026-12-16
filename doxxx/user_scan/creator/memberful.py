"""Memberful availability validator.

Member sites live at ``https://{name}.memberful.com``.

- existing site -> redirect within the site (``/join``, ``/account``)
- unknown name  -> 404 "We couldn't find that page"
"""

import html
import re
from urllib.parse import urlsplit

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result

_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")


def _meta(page: str, prop: str) -> str:
    match = re.search(
        r'<meta[^>]+property=["\']og:' + prop + r'["\'][^>]+content=["\']([^"\']+)', page, re.I
    )
    return html.unescape(match.group(1)).strip() if match else ""


def _profile(page: str):
    return {"name": _meta(page, "title")}, {"avatar": _meta(page, "image")}


def validate_memberful(user: str) -> Result:
    """Check whether a Memberful name is taken."""
    if not _LABEL.fullmatch(user):
        return Result.error("Not a valid Memberful subdomain name")
    url = f"https://{user.lower()}.memberful.com"

    def process(response):
        page = response.text
        status = response.status_code
        if status == 404 and "We couldn't find that page" in page:
            return Result.available(url=url)

        host = (urlsplit(response.headers.get("location", "")).hostname or "").lower()
        location = response.headers.get("location", "")
        if status in (301, 302, 307, 308) and (location.startswith("/") or host == f"{user.lower()}.memberful.com"):
            return Result.taken(url=url)

        return Result.error(f"Unexpected Memberful response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
