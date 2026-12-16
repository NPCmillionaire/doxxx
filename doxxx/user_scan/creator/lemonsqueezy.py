"""Lemon Squeezy availability validator.

Stores live at ``https://{name}.lemonsqueezy.com``.

- existing store -> storefront page, or a redirect to the store's own domain
- unknown name   -> 404 whose Inertia page payload is the ``Error`` component
  with status 404
- reserved names -> 403 (reported as an error)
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


def validate_lemonsqueezy(user: str) -> Result:
    """Check whether a Lemon Squeezy name is taken."""
    if not _LABEL.fullmatch(user):
        return Result.error("Not a valid Lemon Squeezy subdomain name")
    url = f"https://{user.lower()}.lemonsqueezy.com"

    def process(response):
        page = response.text
        status = response.status_code
        payload = html.unescape(page)
        if status == 404 and '"component":"Error"' in payload and '"status":404' in payload:
            return Result.available(url=url)

        if status == 200 and "data-page=" in page and '"component":"Error"' not in html.unescape(page):
            extra, media = _profile(page)
            return Result.taken(url=url, extra=extra, media=media)

        if status in (301, 302, 307, 308):
            host = (urlsplit(response.headers.get("location", "")).hostname or "").lower()
            if host and not host.endswith("lemonsqueezy.com"):
                # Only a live site is forwarded to its own custom domain.
                return Result.taken(url=url, extra={"custom_domain": host})
        return Result.error(f"Unexpected Lemon Squeezy response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
