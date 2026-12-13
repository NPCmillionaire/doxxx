"""Dojoverse username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_dojoverse(user):
    url = f"https://dojoverse.com/members/{user}/"
    show_url = f"https://dojoverse.com/members/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
