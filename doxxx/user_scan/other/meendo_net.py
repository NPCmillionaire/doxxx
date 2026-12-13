"""Meendo username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_meendo_net(user):
    url = f"https://www.meendo.net/profile/{user}"
    show_url = f"https://www.meendo.net/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
