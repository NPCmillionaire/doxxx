"""Exercism developer learning platform profile check."""

import html
import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_USER_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)
_OG_IMAGE_RE = re.compile(
    r'<meta[^>]+(?:content="([^"]+)"[^>]+property="og:image"|property="og:image"[^>]+content="([^"]+)")',
    re.IGNORECASE,
)
_OG_TITLE_RE = re.compile(
    r'<meta[^>]+(?:content="([^"]+)"[^>]+property="og:title"|property="og:title"[^>]+content="([^"]+)")',
    re.IGNORECASE,
)


def validate_exercism(user: str) -> Result:
    """Check whether a public profile exists on Exercism."""
    show_url = f"https://exercism.org/profiles/{user}"
    if not _USER_RE.fullmatch(user):
        return Result.available(url=show_url)

    url = f"https://exercism.org/profiles/{quote(user, safe='')}"

    def process(response) -> Result:
        body = response.text or ""
        title_match = _TITLE_RE.search(body)
        title = html.unescape(title_match.group(1)).strip() if title_match else ""

        if response.status_code == 404 and title.lower() == "exercism":
            return Result.available()

        if response.status_code == 200 and "'s profile on exercism" in title.lower():
            extra: dict[str, str] = {}
            media: dict[str, str] = {}
            og_title = _OG_TITLE_RE.search(body)
            if og_title:
                val = html.unescape(og_title.group(1) or og_title.group(2) or "").strip()
                if val:
                    extra["display_name"] = val.removesuffix("'s profile on Exercism").strip()
            og_img = _OG_IMAGE_RE.search(body)
            if og_img:
                img_url = html.unescape(og_img.group(1) or og_img.group(2) or "").strip()
                if img_url and "assets.exercism.org/profiles/" in img_url:
                    media["avatar"] = img_url
            return Result.taken(extra=extra, media=media)

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(url, process, show_url=show_url, follow_redirects=True)
