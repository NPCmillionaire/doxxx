"""FR-Fans username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_fr_fans_nl(user):
    url = f"https://www.fr-fans.nl/profiel/{user}"
    show_url = f"https://www.fr-fans.nl/profiel/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
