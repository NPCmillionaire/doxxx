"""Spletnik username check (status code verified)."""

from doxxx.core.orchestrator import status_validate


def validate_spletnik_ru(user):
    url = f"https://spletnik.ru/user/{user}"
    show_url = f"https://spletnik.ru/user/{user}"

    return status_validate(url, [404, 410], 200, show_url=show_url)
