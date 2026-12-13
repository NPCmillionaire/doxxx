"""Write.as minimalist publishing platform blog/username check."""

import html
import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_USER_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)
_OG_TITLE_RE = re.compile(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', re.IGNORECASE)
_OG_DESC_RE = re.compile(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', re.IGNORECASE)


def validate_write_as(user: str) -> Result:
    """Check whether a blog alias exists on Write.as."""
    show_url = f"https://write.as/{user}/"
    if not _USER_RE.fullmatch(user):
        return Result.available(url=show_url)

    url = f"https://write.as/{quote(user, safe='')}/"

    def process(response) -> Result:
        body = response.text or ""
        title_match = _TITLE_RE.search(body)
        title = html.unescape(title_match.group(1)).strip() if title_match else ""

        if response.status_code == 404 and "page not found" in title.lower():
            return Result.available()

        if response.status_code == 200 and "write.as" in title.lower() and "page not found" not in title.lower():
            extra: dict[str, str] = {}
            og_title = _OG_TITLE_RE.search(body)
            if og_title:
                extra["display_name"] = html.unescape(og_title.group(1)).strip()
            og_desc = _OG_DESC_RE.search(body)
            if og_desc:
                desc = html.unescape(og_desc.group(1)).strip()
                if desc:
                    extra["bio"] = desc
            return Result.taken(extra=extra)

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(url, process, show_url=show_url, follow_redirects=True)
