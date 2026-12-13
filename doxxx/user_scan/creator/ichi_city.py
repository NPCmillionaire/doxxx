"""ichi.city username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_ichi_city(user):
    url = f"https://ichi.city/profile/{user}"
    show_url = f"https://ichi.city/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
