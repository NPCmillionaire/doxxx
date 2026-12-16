"""Kit availability validator.

Kit (formerly ConvertKit) creator profiles live at ``https://{name}.kit.com``.

- existing profile -> 200 page served by Kit
- unknown name     -> 404 "The page you were looking for doesn't exist"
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


def validate_kit(user: str) -> Result:
    """Check whether a Kit name is taken."""
    if not _LABEL.fullmatch(user):
        return Result.error("Not a valid Kit subdomain name")
    url = f"https://{user.lower()}.kit.com"

    def process(response):
        page = response.text
        status = response.status_code
        if status == 404 and "The page you were looking for doesn't exist" in page:
            return Result.available(url=url)

        if status == 200 and ("kit.com" in page or "convertkit" in page.lower()):
            extra, media = _profile(page)
            return Result.taken(url=url, extra=extra, media=media)

        return Result.error(f"Unexpected Kit response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
