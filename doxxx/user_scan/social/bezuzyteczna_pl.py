"""Bezuzyteczna username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_bezuzyteczna_pl(user):
    url = f"https://bezuzyteczna.pl/uzytkownicy/{user}"
    show_url = f"https://bezuzyteczna.pl/uzytkownicy/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
