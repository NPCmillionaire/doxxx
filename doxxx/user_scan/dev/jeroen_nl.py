"""Jeroen.nl username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_jeroen_nl(user):
    url = f"https://jeroen.nl/profiel/{user}"
    show_url = f"https://jeroen.nl/profiel/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
