"""Anaconda.org user/organization profile check via the public JSON API."""

import re
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result

_USER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


def validate_anaconda(user: str) -> Result:
    """Check whether a username or organization exists on Anaconda.org."""
    show_url = f"https://anaconda.org/{user}"
    if not _USER_RE.fullmatch(user):
        return Result.available(url=show_url)

    url = f"https://api.anaconda.org/user/{quote(user, safe='')}"
    headers = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}

    def process(response) -> Result:
        if response.status_code == 404:
            try:
                err = response.json()
            except ValueError:
                err = {}
            if isinstance(err, dict) and "could not be found" in str(err.get("error", "")).lower():
                return Result.available()
            return Result.error("Unrecognized 404 response from Anaconda")

        if response.status_code == 200:
            try:
                data = response.json()
            except ValueError:
                return Result.error("Unexpected non-JSON response")
            if isinstance(data, dict) and data.get("login"):
                extra: dict[str, str] = {}
                if data.get("name"):
                    extra["display_name"] = str(data["name"]).strip()
                if data.get("user_type"):
                    extra["account_type"] = str(data["user_type"]).strip()
                if data.get("description"):
                    extra["bio"] = str(data["description"]).strip()
                if data.get("company"):
                    extra["company"] = str(data["company"]).strip()
                if data.get("location"):
                    extra["location"] = str(data["location"]).strip()
                if data.get("url"):
                    extra["website"] = str(data["url"]).strip()
                if data.get("created_at"):
                    extra["created"] = str(data["created_at"])[:10]
                return Result.taken(extra=extra)

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(url, process, headers=headers, show_url=show_url, follow_redirects=True)
