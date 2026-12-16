"""JustForFans username availability validator.

Creator pages live at ``https://justfor.fans/{user}`` (``justforfans.com``
redirects there). Neither state is a page: the site answers with a redirect
whose target names the state, so redirects are not followed.

- existing creator -> 302 to ``/ageverify.php`` (profiles sit behind the age gate)
- unknown name     -> 302 to ``/explore.php?error=usernotfound``

Following the redirect lands every name on the same age-gate page, which is
how the old marker check reported nonexistent names as Found.
"""

from urllib.parse import quote

from doxxx.core.impersonate import impersonate_validate
from doxxx.core.result import Result


def validate_justforfans(user: str) -> Result:
    """Check whether a JustForFans creator username is taken."""
    url = f"https://justfor.fans/{quote(user, safe='')}"
    show_url = url

    def process(response):
        location = response.headers.get("location", "") or ""

        if response.status_code in (301, 302, 303, 307, 308):
            if "error=usernotfound" in location:
                return Result.available(url=show_url)
            if "ageverify.php" in location:
                return Result.taken(url=show_url)

        return Result.error(
            f"Unexpected JustForFans response (status {response.status_code}, "
            f"location {location[:80]!r})"
        )

    return impersonate_validate(url, process, show_url=show_url, allow_redirects=False)
