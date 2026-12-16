"""Dreamstime contributor availability validator.

Contributor pages live at ``https://www.dreamstime.com/{user}_info``.

- existing contributor -> 200, titled ``Name (User) - Contributor Profile on Dreamstime``
- unknown name         -> 404, titled ``Error 404 \u2013 Dreamstime``
"""

import html
import re
import urllib.parse

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def _title(page: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    return html.unescape(match.group(1)).strip() if match else ""


def validate_dreamstime(user: str) -> Result:
    encoded_user = urllib.parse.quote(user, safe="")
    url = f"https://www.dreamstime.com/{encoded_user}_info"

    def process(response) -> Result:
        title = _title(response.text)
        if response.status_code == 404 and title.startswith("Error 404"):
            return Result.available(url=url)
        if response.status_code == 200 and "Contributor Profile on Dreamstime" in title:
            name = title.split(" - Contributor Profile")[0]
            return Result.taken(url=url, extra={"name": name.split(" (")[0]})
        return Result.error(f"Unexpected Dreamstime response (status {response.status_code})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
