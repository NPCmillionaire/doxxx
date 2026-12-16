"""Ghost availability validator.

Ghost(Pro) sites live at ``https://{name}.ghost.io``.

- existing site -> 200 page whose generator meta names Ghost, or a redirect to
  a custom domain that serves one
- unknown name  -> 404 "Domain error" page
"""

import html
import re
from urllib.parse import urlsplit

from doxxx.core.impersonate import impersonate_request, impersonate_validate
from doxxx.core.result import Result
from doxxx.core.subdomain import label_problem, on_domain

REDIRECTS = (301, 302, 307, 308)


def _meta(page: str, prop: str) -> str:
    match = re.search(
        r'<meta[^>]+property=["\']og:' + prop + r'["\'][^>]+content=["\']([^"\']+)', page, re.I
    )
    return html.unescape(match.group(1)).strip() if match else ""


def _profile(page: str):
    return {"name": _meta(page, "title")}, {"avatar": _meta(page, "image")}


def _is_site(page: str) -> bool:
    """A marker only a Ghost account page carries (not the marketing site, app or status page)."""
    return bool(re.search(r'<meta name="generator" content="Ghost', page))


def validate_ghost(user: str) -> Result:
    """Check whether a Ghost name is taken."""
    problem = label_problem(user)
    if problem:
        return Result.error(f"Not a Ghost account name: {problem}")
    url = f"https://{user.lower()}.ghost.io"

    def process(response):
        page = response.text
        status = response.status_code
        if status == 404 and "Domain error" in page:
            return Result.available(url=url)

        if status == 200 and _is_site(page):
            extra, media = _profile(page)
            return Result.taken(url=url, extra=extra, media=media)

        if status in REDIRECTS:
            location = response.headers.get("location", "")
            host = (urlsplit(location).hostname or "").lower()
            if host and not on_domain(host, 'ghost.io', 'ghost.org'):
                # A custom domain counts only once it is shown to be a Ghost site:
                # system names redirect off-platform too (www.ghost.io -> ghost.org).
                try:
                    destination = impersonate_request(location, allow_redirects=True)
                except Exception as e:
                    return Result.error(f"Could not confirm custom domain {host}: {e}")
                if destination.status_code == 200 and _is_site(destination.text):
                    extra, media = _profile(destination.text)
                    return Result.taken(url=url, extra={"custom_domain": host, **extra}, media=media)
                return Result.error(f"Redirects to {host}, which is not a Ghost site")
        return Result.error(f"Unexpected Ghost response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
