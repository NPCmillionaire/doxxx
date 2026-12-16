"""Memberful availability validator.

Member sites live at ``https://{name}.memberful.com``.

- existing site -> redirect to its own ``/join`` page
- unknown name  -> 404 "We couldn't find that page"
"""

import html
import re
from urllib.parse import urlsplit

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result
from doxxx.core.subdomain import label_problem

REDIRECTS = (301, 302, 307, 308)


def _meta(page: str, prop: str) -> str:
    match = re.search(
        r'<meta[^>]+property=["\']og:' + prop + r'["\'][^>]+content=["\']([^"\']+)', page, re.I
    )
    return html.unescape(match.group(1)).strip() if match else ""


def _profile(page: str):
    return {"name": _meta(page, "title")}, {"avatar": _meta(page, "image")}


def _is_site(page: str) -> bool:
    """Memberful answers both states with redirects, so a 200 page is never a verdict."""
    return False


def validate_memberful(user: str) -> Result:
    """Check whether a Memberful name is taken."""
    problem = label_problem(user)
    if problem:
        return Result.error(f"Not a Memberful account name: {problem}")
    url = f"https://{user.lower()}.memberful.com"

    def process(response):
        page = response.text
        status = response.status_code
        if status == 404 and "We couldn't find that page" in page:
            return Result.available(url=url)

        if status == 200 and _is_site(page):
            extra, media = _profile(page)
            return Result.taken(url=url, extra=extra, media=media)
        target = urlsplit(response.headers.get("location", ""))
        host = (target.hostname or f"{user.lower()}.memberful.com").lower()
        if status in REDIRECTS and host == f"{user.lower()}.memberful.com" and target.path.startswith("/join"):
            return Result.taken(url=url)
        return Result.error(f"Unexpected Memberful response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
