"""Manifold Markets public user profile check via the official v0 JSON API."""

from datetime import datetime, timezone
from urllib.parse import quote

from doxxx.core.orchestrator import generic_validate
from doxxx.core.result import Result


def validate_manifold(user: str) -> Result:
    """Check whether a username exists on Manifold Markets."""
    show_url = f"https://manifold.markets/{user}"
    url = f"https://api.manifold.markets/v0/user/{quote(user, safe='')}"
    headers = {"User-Agent": "doxxx/1.5", "Accept": "application/json"}

    def process(response) -> Result:
        if response.status_code == 404:
            try:
                err = response.json()
            except ValueError:
                err = {}
            if isinstance(err, dict) and "user not found" in str(err.get("message", "")).lower():
                return Result.available()
            return Result.error("Unrecognized 404 response from Manifold Markets")

        if response.status_code == 200:
            try:
                data = response.json()
            except ValueError:
                return Result.error("Unexpected non-JSON response")
            if isinstance(data, dict) and data.get("username"):
                extra: dict[str, str | int] = {}
                media: dict[str, str] = {}
                if data.get("name"):
                    extra["display_name"] = str(data["name"]).strip()
                if data.get("bio"):
                    extra["bio"] = str(data["bio"]).strip()
                if data.get("website"):
                    extra["website"] = str(data["website"]).strip()
                if data.get("twitterHandle"):
                    extra["twitter"] = str(data["twitterHandle"]).strip()
                if data.get("discordHandle"):
                    extra["discord"] = str(data["discordHandle"]).strip()
                if isinstance(data.get("followerCountCached"), int):
                    extra["followers"] = data["followerCountCached"]
                created_ms = data.get("createdTime")
                if isinstance(created_ms, (int, float)) and created_ms > 0:
                    dt = datetime.fromtimestamp(created_ms / 1000, tz=timezone.utc)
                    extra["created"] = dt.strftime("%Y-%m-%d")
                if data.get("avatarUrl"):
                    media["avatar"] = str(data["avatarUrl"]).strip()
                if data.get("bannerUrl"):
                    media["banner"] = str(data["bannerUrl"]).strip()
                return Result.taken(extra=extra, media=media)

        return Result.error(f"Unexpected HTTP {response.status_code}")

    return generic_validate(url, process, headers=headers, show_url=show_url, follow_redirects=True)
