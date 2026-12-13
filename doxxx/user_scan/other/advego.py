"""Advego username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_advego(user):
    url = f"https://advego.com/profile/{user}/author/"
    show_url = f"https://advego.com/profile/{user}/author/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
