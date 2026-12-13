"""Gesundheitsfrage username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_gesundheitsfrage_net(user):
    url = f"https://www.gesundheitsfrage.net/nutzer/{user}"
    show_url = f"https://www.gesundheitsfrage.net/nutzer/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
