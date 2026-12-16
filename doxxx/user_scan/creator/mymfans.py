"""MYM username availability validator.

Creator pages live at ``https://mym.fans/{user}``.

- unknown name     -> 404, titled ``There\u2019s nothing here...``
- existing creator -> 200 page whose canonical URL is that profile. Anything
  else (including a 200 for another page) is an error, never Found.
"""

import html
import re
from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def _title(page: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    return html.unescape(match.group(1)).strip() if match else ""


def validate_mymfans(user: str) -> Result:
    """Check whether a MYM username is taken."""
    url = f"https://mym.fans/{quote(user, safe='')}"

    def process(response):
        page = response.text
        status = response.status_code
        title = _title(page)
        if status == 404 and title.startswith("There\u2019s nothing here"):
            return Result.available(url=url)

        canonical = re.search(
            r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', page, re.I
        ) or re.search(r'<meta[^>]+property=["\']og:url["\'][^>]+content=["\']([^"\']+)', page, re.I)
        if (
            status == 200
            and canonical
            and canonical.group(1).rstrip("/").lower() == f"https://mym.fans/{user}".lower()
        ):
            return Result.taken(url=url, extra={"name": title})

        return Result.error(f"Unexpected MYM response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
