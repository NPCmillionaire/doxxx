"""TrueAchievements username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_trueachievements(user):
    url = f"https://www.trueachievements.com/gamer/{user}"
    show_url = f"https://www.trueachievements.com/gamer/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
