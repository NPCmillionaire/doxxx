"""Sellfy availability validator.

Stores live at ``https://{name}.sellfy.store`` (``{name}.sellfy.com`` never
resolves, which is why the old module only ever errored).

- existing store -> 200 storefront served by Sellfy
- unknown name   -> 404 "Page not found"
"""

import html
import re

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


def validate_sellfy(user: str) -> Result:
    """Check whether a Sellfy name is taken."""
    if not _LABEL.fullmatch(user):
        return Result.error("Not a valid Sellfy subdomain name")
    url = f"https://{user.lower()}.sellfy.store"

    def process(response):
        page = response.text
        status = response.status_code
        if status == 404 and "<title>Page not found</title>" in page:
            return Result.available(url=url)

        if status == 200 and "sellfy" in page.lower():
            extra, media = _profile(page)
            return Result.taken(url=url, extra=extra, media=media)

        return Result.error(f"Unexpected Sellfy response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
