"""fronteers.nl username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_fronteers_nl(user):
    url = f"https://www.fronteers.nl/nl/leden/{user}/"
    show_url = f"https://www.fronteers.nl/nl/leden/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
