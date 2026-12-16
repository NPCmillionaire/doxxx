"""Podia availability validator.

Creator sites live at ``https://{name}.podia.com``.

- existing site -> 200 page served from Podia's CDN, or a redirect to a custom
  domain that serves one
- unknown name  -> 404 "Podia: This site doesn't exist"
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
    """A marker only a Podia account page carries (not the marketing site, app or status page)."""
    return 'cdn.podia.com' in page


def validate_podia(user: str) -> Result:
    """Check whether a Podia name is taken."""
    problem = label_problem(user)
    if problem:
        return Result.error(f"Not a Podia account name: {problem}")
    url = f"https://{user.lower()}.podia.com"

    def process(response):
        page = response.text
        status = response.status_code
        if status == 404 and "This site doesn\u2019t exist" in page:
            return Result.available(url=url)

        if status == 200 and _is_site(page):
            extra, media = _profile(page)
            return Result.taken(url=url, extra=extra, media=media)

        if status in REDIRECTS:
            location = response.headers.get("location", "")
            host = (urlsplit(location).hostname or "").lower()
            if host and not on_domain(host, 'podia.com'):
                # A custom domain counts only once it is shown to be a Podia site:
                # system names redirect off-platform too (www.ghost.io -> ghost.org).
                try:
                    destination = impersonate_request(location, allow_redirects=True)
                except Exception as e:
                    return Result.error(f"Could not confirm custom domain {host}: {e}")
                if destination.status_code == 200 and _is_site(destination.text):
                    extra, media = _profile(destination.text)
                    return Result.taken(url=url, extra={"custom_domain": host, **extra}, media=media)
                return Result.error(f"Redirects to {host}, which is not a Podia site")
        return Result.error(f"Unexpected Podia response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
