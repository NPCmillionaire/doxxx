"""Platzi username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_platzi(user):
    url = f"https://platzi.com/p/{user}/"
    show_url = f"https://platzi.com/p/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
