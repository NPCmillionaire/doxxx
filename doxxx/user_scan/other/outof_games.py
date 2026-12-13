"""outof.games username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_outof_games(user):
    url = f"https://outof.games/members/{user}/"
    show_url = f"https://outof.games/members/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
