"""Buttondown newsletter platform creator profile check."""

import html
import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_USER_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_OG_TITLE_RE = re.compile(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', re.IGNORECASE)
_OG_DESC_RE = re.compile(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', re.IGNORECASE)
_OG_IMAGE_RE = re.compile(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', re.IGNORECASE)


def validate_buttondown(user: str) -> Result:
    """Check whether a newsletter handle exists on Buttondown."""
    show_url = f"https://buttondown.com/{user}"
    if not _USER_RE.fullmatch(user):
        return Result.available(url=show_url)

    url = f"https://buttondown.com/{quote(user, safe='')}"

    def process(response) -> Result:
        body = response.text or ""
        body_lower = body.lower()

        if response.status_code == 404 and "not found" in body_lower:
            return Result.available()

        if response.status_code == 200 and "buttondown" in body_lower:
            og_title = _OG_TITLE_RE.search(body)
            if og_title:
                extra: dict[str, str] = {
                    "display_name": html.unescape(og_title.group(1)).strip()
                }
                media: dict[str, str] = {}
                og_desc = _OG_DESC_RE.search(body)
                if og_desc:
                    desc = html.unescape(og_desc.group(1)).strip()
                    if desc:
                        extra["bio"] = desc
                og_img = _OG_IMAGE_RE.search(body)
                if og_img:
                    img = html.unescape(og_img.group(1)).strip()
                    if img and "assets.buttondown.email/icons/" in img:
                        media["avatar"] = img
                return Result.taken(extra=extra, media=media)

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(url, process, show_url=show_url, follow_redirects=True)
