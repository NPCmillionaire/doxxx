"""Sellfy availability validator.

Stores live at ``https://{name}.sellfy.store`` (``{name}.sellfy.com`` never
resolves).

- existing store -> 200 storefront served by Sellfy
- unknown name   -> 404 "Page not found"
"""

import html
import re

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
    """A marker only a Sellfy account page carries (not the marketing site, app or status page)."""
    return 'sellfy' in page.lower() and 'property="og:title"' in page


def validate_sellfy(user: str) -> Result:
    """Check whether a Sellfy name is taken."""
    problem = label_problem(user)
    if problem:
        return Result.error(f"Not a Sellfy account name: {problem}")
    url = f"https://{user.lower()}.sellfy.store"

    def process(response):
        page = response.text
        status = response.status_code
        if status == 404 and "<title>Page not found</title>" in page:
            return Result.available(url=url)

        if status == 200 and _is_site(page):
            extra, media = _profile(page)
            return Result.taken(url=url, extra=extra, media=media)
        return Result.error(f"Unexpected Sellfy response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
