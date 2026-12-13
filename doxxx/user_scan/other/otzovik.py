"""Otzovik username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_otzovik(user):
    url = f"https://otzovik.com/profile/{user}"
    show_url = f"https://otzovik.com/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
