"""FanCentro username availability validator.

Creator pages live at ``https://fancentro.com/{user}``.

- existing creator -> 200, titled ``Name - Exclusive Videos, Private Snaps...``
- unknown name     -> 404, titled ``Page Not Found``
- site pages (``/creators``, ...) redirect and are reported as errors
"""

import html
import re
from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def _title(page: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", page, re.S | re.I)
    return html.unescape(match.group(1)).strip() if match else ""


def validate_fancentro(user: str) -> Result:
    """Check whether a FanCentro username is taken."""
    url = f"https://fancentro.com/{quote(user, safe='')}"

    def process(response):
        page = response.text
        status = response.status_code
        title = _title(page)
        if status == 404 and title == "Page Not Found":
            return Result.available(url=url)

        if status == 200 and " - Exclusive Videos" in title:
            return Result.taken(url=url, extra={"name": title.split(" - Exclusive Videos")[0]})

        return Result.error(f"Unexpected FanCentro response (status {status})")

    return impersonate_validate(url, process, show_url=url, allow_redirects=False)
