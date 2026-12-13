"""Truesteamachievements username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_truesteamachievements(user):
    url = f"https://truesteamachievements.com/gamer/{user}"
    show_url = f"https://truesteamachievements.com/gamer/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
