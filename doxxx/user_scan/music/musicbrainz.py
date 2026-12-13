"""MusicBrainz editor profile check."""

import html
import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)
_MEMBER_SINCE_RE = re.compile(r"<th>\s*Member since:\s*</th>\s*<td>([^<]+)</td>", re.IGNORECASE)
_TYPE_RE = re.compile(r"<th>\s*Type:\s*</th>\s*<td>([^<]+)</td>", re.IGNORECASE)
_HOMEPAGE_RE = re.compile(r'<th>\s*Homepage:\s*</th>\s*<td><a[^>]+href="([^"]+)"', re.IGNORECASE)


def validate_musicbrainz(user: str) -> Result:
    """Check whether an editor profile exists on MusicBrainz."""
    show_url = f"https://musicbrainz.org/user/{user}"
    url = f"https://musicbrainz.org/user/{quote(user, safe='')}"

    def process(response) -> Result:
        body = response.text or ""
        title_match = _TITLE_RE.search(body)
        title = html.unescape(title_match.group(1)).strip() if title_match else ""

        if "verifying your browser" in title.lower():
            return Result.error("Blocked by bot challenge")

        if response.status_code == 404 and "editor not found" in title.lower():
            return Result.available()

        if response.status_code == 200 and title.lower().startswith("editor ") and "musicbrainz" in title.lower():
            extra: dict[str, str] = {}
            since = _MEMBER_SINCE_RE.search(body)
            if since:
                extra["member_since"] = html.unescape(since.group(1)).strip()
            utype = _TYPE_RE.search(body)
            if utype:
                extra["account_type"] = html.unescape(utype.group(1)).strip()
            homepage = _HOMEPAGE_RE.search(body)
            if homepage:
                extra["website"] = html.unescape(homepage.group(1)).strip()
            return Result.taken(extra=extra)

        return Result.error(f"Unexpected HTTP {response.status_code}")

    headers = {"User-Agent": "doxxx/1.5 (https://github.com/legitbizXYZ/doxxx)"}
    return generic_validate(
        url, process, headers=headers, show_url=show_url, follow_redirects=True
    )
