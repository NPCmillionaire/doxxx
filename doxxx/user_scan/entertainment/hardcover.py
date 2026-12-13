"""Hardcover (book tracking community) user profile check."""

import html
import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_USER_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)
_OG_TITLE_RE = re.compile(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', re.IGNORECASE)
_OG_DESC_RE = re.compile(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', re.IGNORECASE)
_OG_IMAGE_RE = re.compile(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', re.IGNORECASE)


def validate_hardcover(user: str) -> Result:
    """Check whether a reader profile exists on Hardcover."""
    show_url = f"https://hardcover.app/@{user}"
    if not _USER_RE.fullmatch(user):
        return Result.available(url=show_url)

    url = f"https://hardcover.app/@{quote(user, safe='')}"

    def process(response) -> Result:
        body = response.text or ""
        title_match = _TITLE_RE.search(body)
        title = html.unescape(title_match.group(1)).strip() if title_match else ""

        if response.status_code == 404 and "page not found" in title.lower():
            return Result.available()

        if response.status_code == 200:
            og_title = _OG_TITLE_RE.search(body)
            if og_title and f"@{user.lower()}" in html.unescape(og_title.group(1)).lower():
                extra: dict[str, str] = {}
                media: dict[str, str] = {}
                raw_title = html.unescape(og_title.group(1)).strip()
                display = raw_title.split(" - @", 1)[0].strip()
                if display:
                    extra["display_name"] = display
                og_desc = _OG_DESC_RE.search(body)
                if og_desc:
                    desc = html.unescape(og_desc.group(1)).strip()
                    if desc:
                        extra["bio"] = desc
                og_img = _OG_IMAGE_RE.search(body)
                if og_img:
                    media["avatar"] = html.unescape(og_img.group(1)).strip()
                return Result.taken(extra=extra, media=media)

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(url, process, show_url=show_url, follow_redirects=True)
