"""Micro.blog user profile check via the public JSON Feed endpoint."""

import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_USER_RE = re.compile(r"^[A-Za-z0-9_]{1,64}$")


def validate_micro_blog(user: str) -> Result:
    """Check whether a user profile exists on Micro.blog."""
    show_url = f"https://micro.blog/{user}"
    if not _USER_RE.fullmatch(user):
        return Result.available(url=show_url)

    url = f"https://micro.blog/posts/{quote(user, safe='')}"
    headers = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}

    def process(response) -> Result:
        if response.status_code == 404 and "user not found" in (response.text or "").lower():
            return Result.available()

        if response.status_code == 200:
            try:
                data = response.json()
            except ValueError:
                return Result.error("Unexpected non-JSON response")
            mb = data.get("_microblog") if isinstance(data, dict) else None
            if isinstance(mb, dict) and mb.get("username"):
                extra: dict[str, str] = {}
                media: dict[str, str] = {}
                title = str(data.get("title") or "").strip()
                if title.startswith("Micro.blog - "):
                    extra["display_name"] = title.removeprefix("Micro.blog - ").strip()
                if mb.get("bio"):
                    extra["bio"] = str(mb["bio"]).strip()
                author = data.get("author")
                if isinstance(author, dict):
                    if author.get("url"):
                        extra["website"] = str(author["url"]).strip()
                    if author.get("avatar"):
                        media["avatar"] = str(author["avatar"]).strip()
                return Result.taken(extra=extra, media=media)

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(url, process, headers=headers, show_url=show_url, follow_redirects=True)
