"""Dangerousthings.com username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_forum_dangerousthings_com(user):
    url = f"https://forum.dangerousthings.com/u/{user}"
    show_url = f"https://forum.dangerousthings.com/u/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
