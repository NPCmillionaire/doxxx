"""Stan username availability validator.

Stores live at ``https://stan.store/{user}``.

- existing store -> 200, titled ``Name (@handle) | Stan``
- unknown name   -> 404, titled just ``Stan``
"""

import html
import re
from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def _title(page: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    return html.unescape(match.group(1)).strip() if match else ""


def validate_stanstore(user: str) -> Result:
    """Check whether a Stan username is taken."""
    url = f"https://stan.store/{quote(user, safe='')}"

    def process(response):
        page = response.text
        status = response.status_code
        title = _title(page)
        if status == 404 and title == "Stan":
            return Result.available(url=url)

        if status == 200 and f"(@{user.lower()})" in title.lower():
            return Result.taken(url=url, extra={"name": title.split(" (@")[0]})

        return Result.error(f"Unexpected Stan response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
