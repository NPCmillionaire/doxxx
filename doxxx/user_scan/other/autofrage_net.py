"""Autofrage username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_autofrage_net(user):
    url = f"https://www.autofrage.net/nutzer/{user}"
    show_url = f"https://www.autofrage.net/nutzer/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
