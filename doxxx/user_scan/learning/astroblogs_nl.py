"""Astroblogs username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_astroblogs_nl(user):
    url = f"https://www.astroblogs.nl/forums/users/{user}/"
    show_url = f"https://www.astroblogs.nl/forums/users/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
