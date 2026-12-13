"""Wolpy username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_wolpy(user):
    url = f"https://wolpy.com/{user}/profile"
    show_url = f"https://wolpy.com/{user}/profile"

    return status_validate(url, [404, 410], 200, show_url=show_url)
