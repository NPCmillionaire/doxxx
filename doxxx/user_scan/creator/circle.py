"""Circle availability validator.

Communities live at ``https://{name}.circle.so``; both states are redirects.

- existing community -> redirect into the community itself (same host), not to
  the app's ``/users/sign_in``
- unknown name       -> redirect to Circle's marketing site ``https://circle.so/``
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
    """Circle answers both states with redirects, so a 200 page is never a verdict."""
    return False


def validate_circle(user: str) -> Result:
    """Check whether a Circle name is taken."""
    problem = label_problem(user)
    if problem:
        return Result.error(f"Not a Circle account name: {problem}")
    url = f"https://{user.lower()}.circle.so"

    def process(response):
        page = response.text
        status = response.status_code
        location = response.headers.get("location", "")
        if status in REDIRECTS and location.rstrip("/") == "https://circle.so":
            return Result.available(url=url)

        if status == 200 and _is_site(page):
            extra, media = _profile(page)
            return Result.taken(url=url, extra=extra, media=media)
        target = urlsplit(location)
        if (
            status in REDIRECTS
            and (target.hostname or "").lower() == f"{user.lower()}.circle.so"
            and not target.path.startswith("/users/")
        ):
            return Result.taken(url=url)
        return Result.error(f"Unexpected Circle response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
