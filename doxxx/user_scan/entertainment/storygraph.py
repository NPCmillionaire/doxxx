"""The StoryGraph book-tracking community user profile check."""

import html
import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_USER_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)


def validate_storygraph(user: str) -> Result:
    """Check whether a reader profile exists on The StoryGraph."""
    show_url = f"https://app.thestorygraph.com/profile/{user}"
    if not _USER_RE.fullmatch(user):
        return Result.available(url=show_url)

    url = f"https://app.thestorygraph.com/profile/{quote(user, safe='')}"

    def process(response) -> Result:
        body = response.text or ""
        title_match = _TITLE_RE.search(body)
        title = html.unescape(title_match.group(1)).strip() if title_match else ""
        title_lower = title.lower()

        if response.status_code in (200, 404) and title_lower == "not found | the storygraph":
            return Result.available()

        if response.status_code == 200 and title_lower == f"{user.lower()} | the storygraph":
            return Result.taken()

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(url, process, show_url=show_url, follow_redirects=True)
