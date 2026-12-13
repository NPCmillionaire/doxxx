"""MetaCPAN (Perl/CPAN) author profile check via the public FastAPI endpoint."""

import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_PAUSEID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9-]{1,19}$")


def validate_metacpan(user: str) -> Result:
    """Check whether a PAUSE author ID exists on MetaCPAN."""
    show_url = f"https://metacpan.org/author/{user.upper()}"
    if not _PAUSEID_RE.fullmatch(user):
        return Result.available(url=show_url)

    pauseid = user.upper()
    url = f"https://fastapi.metacpan.org/v1/author/{quote(pauseid, safe='')}"
    headers = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}

    def process(response) -> Result:
        if response.status_code == 404:
            try:
                err = response.json()
            except ValueError:
                err = {}
            if isinstance(err, dict) and err.get("code") == 404:
                return Result.available()
            return Result.error("Unrecognized 404 response from MetaCPAN")

        if response.status_code == 200:
            try:
                data = response.json()
            except ValueError:
                return Result.error("Unexpected non-JSON response")
            if isinstance(data, dict) and data.get("pauseid"):
                extra: dict[str, str] = {"pauseid": str(data["pauseid"])}
                media: dict[str, str] = {}
                if data.get("name"):
                    extra["display_name"] = str(data["name"]).strip()
                if data.get("city"):
                    extra["city"] = str(data["city"]).strip()
                if data.get("country"):
                    extra["country"] = str(data["country"]).strip()
                websites = data.get("website")
                if isinstance(websites, list):
                    clean = [str(w).strip() for w in websites if w]
                    if clean:
                        extra["website"] = ", ".join(clean[:3])
                if data.get("gravatar_url"):
                    media["avatar"] = str(data["gravatar_url"]).strip()
                return Result.taken(extra=extra, media=media)

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(url, process, headers=headers, show_url=show_url, follow_redirects=True)
