"""Mylot username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_mylot(user):
    url = f"https://www.mylot.com/{user}"
    show_url = f"https://www.mylot.com/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
