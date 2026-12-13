"""dalek.zone username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_dalek_zone(user):
    url = f"https://dalek.zone/a/{user}"
    show_url = f"https://dalek.zone/a/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
