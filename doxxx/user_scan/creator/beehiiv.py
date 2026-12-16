"""beehiiv availability validator.

Publications live at ``https://{name}.beehiiv.com``.

- existing publication -> 200 page served by beehiiv, or a redirect to its custom domain
- unknown name         -> 404 whose whole body is ``404 Not found``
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


def validate_beehiiv(user: str) -> Result:
    """Check whether a beehiiv name is taken."""
    if not _LABEL.fullmatch(user):
        return Result.error("Not a valid beehiiv subdomain name")
    url = f"https://{user.lower()}.beehiiv.com"

    def process(response):
        page = response.text
        status = response.status_code
        if status == 404 and page.strip().lower() == "404 not found":
            return Result.available(url=url)

        if status == 200 and "beehiiv" in page:
            extra, media = _profile(page)
            return Result.taken(url=url, extra=extra, media=media)

        if status in (301, 302, 307, 308):
            host = (urlsplit(response.headers.get("location", "")).hostname or "").lower()
            if host and not host.endswith("beehiiv.com"):
                # Only a live site is forwarded to its own custom domain.
                return Result.taken(url=url, extra={"custom_domain": host})
        return Result.error(f"Unexpected beehiiv response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
