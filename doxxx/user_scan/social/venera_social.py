"""venera.social username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_venera_social(user):
    url = f"https://venera.social/profile/{user}"
    show_url = f"https://venera.social/profile/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
