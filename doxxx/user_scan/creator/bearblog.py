"""Bear Blog subdomain availability check (`https://{user}.bearblog.dev`)."""

import html
import re

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_SUBDOMAIN_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_OG_TITLE_RE = re.compile(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', re.IGNORECASE)
_OG_DESC_RE = re.compile(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', re.IGNORECASE)


def validate_bearblog(user: str) -> Result:
    """Check whether a Bear Blog subdomain is taken."""
    slug = user.lower()
    show_url = f"https://{slug}.bearblog.dev/"
    if not _SUBDOMAIN_RE.fullmatch(slug):
        return Result.available(url=show_url)

    url = show_url

    def process(response) -> Result:
        body = response.text or ""
        body_lower = body.lower()

        if response.status_code == 404 and "this page doesn't exist" in body_lower:
            return Result.available()

        if response.status_code == 200 and "powered by bear blog" in body_lower:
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
