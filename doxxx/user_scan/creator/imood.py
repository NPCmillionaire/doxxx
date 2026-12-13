"""Imood username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_imood(user):
    url = f"https://www.imood.com/users/{user}"
    show_url = f"https://www.imood.com/users/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
