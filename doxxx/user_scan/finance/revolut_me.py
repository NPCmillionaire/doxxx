"""Revolut.me username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_revolut_me(user):
    url = f"https://revolut.me/api/web-profile/{user}"
    show_url = f"https://revolut.me/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
