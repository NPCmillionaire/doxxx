"""Circle availability validator.

Communities live at ``https://{name}.circle.so``; both states are redirects.

- existing community -> redirect into the community itself (same host)
- unknown name       -> redirect to Circle's marketing site ``https://circle.so/``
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


def validate_circle(user: str) -> Result:
    """Check whether a Circle name is taken."""
    if not _LABEL.fullmatch(user):
        return Result.error("Not a valid Circle subdomain name")
    url = f"https://{user.lower()}.circle.so"

    def process(response):
        status = response.status_code
        if status in (301, 302, 307, 308) and response.headers.get("location", "").rstrip("/") == "https://circle.so":
            return Result.available(url=url)

        location = response.headers.get("location", "")
        host = (urlsplit(location).hostname or "").lower()
        if status in (301, 302, 307, 308) and host == f"{user.lower()}.circle.so":
            return Result.taken(url=url)

        return Result.error(f"Unexpected Circle response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
