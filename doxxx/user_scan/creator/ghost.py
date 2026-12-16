"""Ghost availability validator.

Ghost(Pro) sites live at ``https://{name}.ghost.io``.

- existing site -> 200 page whose generator meta names Ghost, or a redirect to its custom domain
- unknown name  -> 404 "Domain error" page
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


def validate_ghost(user: str) -> Result:
    """Check whether a Ghost name is taken."""
    if not _LABEL.fullmatch(user):
        return Result.error("Not a valid Ghost subdomain name")
    url = f"https://{user.lower()}.ghost.io"

    def process(response):
        page = response.text
        status = response.status_code
        if status == 404 and "Domain error" in page:
            return Result.available(url=url)

        if status == 200 and re.search(r'<meta name="generator" content="Ghost', page):
            extra, media = _profile(page)
            return Result.taken(url=url, extra=extra, media=media)

        if status in (301, 302, 307, 308):
            host = (urlsplit(response.headers.get("location", "")).hostname or "").lower()
            if host and not host.endswith("ghost.io"):
                # Only a live site is forwarded to its own custom domain.
                return Result.taken(url=url, extra={"custom_domain": host})
        return Result.error(f"Unexpected Ghost response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
