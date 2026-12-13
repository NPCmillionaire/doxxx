"""doctissimo username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_club_doctissimo_fr(user):
    url = f"https://club.doctissimo.fr/{user}/"
    show_url = f"https://club.doctissimo.fr/{user}/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
