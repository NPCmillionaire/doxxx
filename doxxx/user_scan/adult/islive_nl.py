"""Islive username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_islive_nl(user):
    url = f"https://www.islive.nl/profile/{user}"
    show_url = f"https://www.islive.nl/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
