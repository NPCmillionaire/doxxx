"""Kwejk username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_kwejk_pl(user):
    url = f"https://kwejk.pl/uzytkownik/{user}#/tablica/"
    show_url = f"https://kwejk.pl/uzytkownik/{user}#/tablica/"

    return status_validate(url, [404, 410], 200, show_url=show_url)
