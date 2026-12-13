"""NuGet Gallery (.NET package registry) user/organization profile check."""

import html
import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_USER_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)
_AVATAR_RE = re.compile(r'src="(https://www\.gravatar\.com/avatar/[^"]+)"', re.IGNORECASE)


def validate_nuget(user: str) -> Result:
    """Check whether a profile exists on NuGet Gallery."""
    show_url = f"https://www.nuget.org/profiles/{user}"
    if not _USER_RE.fullmatch(user):
        return Result.available(url=show_url)

    url = f"https://www.nuget.org/profiles/{quote(user, safe='')}"

    def process(response) -> Result:
        body = response.text or ""
        title_match = _TITLE_RE.search(body)
        title = html.unescape(title_match.group(1)).strip() if title_match else ""
        title_norm = re.sub(r"\s+", " ", title)

        if response.status_code == 404 and "page not found" in title_norm.lower():
            return Result.available()

        if (
            response.status_code == 200
            and "nuget gallery" in title_norm.lower()
            and f"| {user.lower()}" in title_norm.lower()
        ):
            extra: dict[str, str] = {}
            media: dict[str, str] = {}
            avatar_match = _AVATAR_RE.search(body)
            if avatar_match:
                media["avatar"] = html.unescape(avatar_match.group(1))
            return Result.taken(extra=extra, media=media)

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(
        url, process, show_url=show_url, follow_redirects=True, timeout=12.0
    )
