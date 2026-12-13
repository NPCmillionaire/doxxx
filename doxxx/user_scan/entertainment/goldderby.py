"""Goldderby username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_goldderby(user):
    url = f"https://www.goldderby.com/members/{user}/"
    show_url = f"https://www.goldderby.com/members/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
