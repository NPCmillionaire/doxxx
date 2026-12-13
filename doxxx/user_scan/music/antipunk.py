"""Antipunk username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_antipunk(user):
    url = f"https://antipunk.com/users/{user}"
    show_url = f"https://antipunk.com/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
