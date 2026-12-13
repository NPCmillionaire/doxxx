"""Dartsnieuws username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_dartsnieuws(user):
    url = f"https://dartsnieuws.com/user/{user}"
    show_url = f"https://dartsnieuws.com/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
