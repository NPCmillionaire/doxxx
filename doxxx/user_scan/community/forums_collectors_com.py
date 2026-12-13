"""collectors.com username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_forums_collectors_com(user):
    url = f"https://forums.collectors.com/profile/{user}"
    show_url = f"https://forums.collectors.com/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
