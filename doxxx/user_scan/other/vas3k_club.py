"""vas3k.club username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_vas3k_club(user):
    url = f"https://vas3k.club/user/{user}/"
    show_url = f"https://vas3k.club/user/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
