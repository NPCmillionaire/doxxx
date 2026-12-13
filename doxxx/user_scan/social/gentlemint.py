"""Gentlemint username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_gentlemint(user):
    url = f"https://gentlemint.com/users/{user}/"
    show_url = f"https://gentlemint.com/users/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
