"""Flirtmee username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_flirtmee_nl(user):
    url = f"https://www.flirtmee.nl/profiel/profile/{user}"
    show_url = f"https://www.flirtmee.nl/profiel/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
